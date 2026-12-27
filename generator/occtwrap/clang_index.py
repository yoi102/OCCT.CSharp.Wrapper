"""Read declarations from Clang AST JSON; do not parse C++ declarations with regex."""
from __future__ import annotations

from concurrent.futures import ProcessPoolExecutor, as_completed
from dataclasses import asdict
from pathlib import Path
import gzip
import hashlib
import json
import os
import re
import shlex
import subprocess

from .model import Header, Method, Parameter, Record, Field, read_json, sha256, write_json
from .header_context import prerequisites, ordered_headers


# D179: Clang keeps typedef sugar inside template arguments, so Graphic3d_Vec4ub
# desugars to NCollection_Vec4<uint8_t> while the reviewed instance is
# NCollection_Vec4<unsigned char> (one C++ type, two spellings). Only the 8/16/32-bit
# fixed-width typedefs are normalized: they are the same fundamental type on every
# supported ABI. 64-bit typedefs differ (long vs long long) and keep their spelling.
FIXED_WIDTH_ARGUMENTS = {'int8_t': 'signed char', 'uint8_t': 'unsigned char', 'int16_t': 'short',
                         'uint16_t': 'unsigned short', 'int32_t': 'int', 'uint32_t': 'unsigned int'}
FIXED_WIDTH_ARGUMENT = re.compile(r'(?<=[<,])(\s*)(?:std::)?(u?int(?:8|16|32)_t)(?=\s*[,>])')


def canonical(spelling: str) -> str:
    value = (spelling.replace("occ::handle<", "opencascade::handle<").replace("class ", "").replace("struct ", "").replace("enum ", "")
             .replace("std::basic_ostream<char>", "std::ostream")
             .replace("std::basic_istream<char>", "std::istream")
             .replace("std::basic_string<char>", "std::string"))
    return FIXED_WIDTH_ARGUMENT.sub(lambda match: match.group(1) + FIXED_WIDTH_ARGUMENTS[match.group(2)], value)


def type_name(node: dict) -> str:
    value = node.get("type", {})
    spelled = value.get("qualType", "void")
    desugared = value.get("desugaredQualType", spelled)
    # Clang's canonical printer can omit all default template arguments after
    # a forward declaration introduces a default (math_VectorBase<double> then
    # prints math_VectorBase<>). Keep explicit arguments from the same AST node;
    # never infer their values from another translation unit or header text.
    if re.search(r"<\s*>", desugared) and "<" in spelled and not re.search(r"<\s*>", spelled):
        return canonical(spelled)
    return canonical(desugared)


def result_type(function_type: str) -> str:
    """Read the return prefix of a Clang function-type spelling, including T &(…)."""
    depth = 0
    for position, character in enumerate(function_type):
        if character == "<":
            depth += 1
        elif character == ">":
            depth -= 1
        elif character == "(" and depth == 0:
            # Function/array pointer returns require declarator rules we do not
            # expose. Preserve their spelling so policy records the exclusion.
            if function_type[position + 1:].lstrip().startswith(("*", "&")):
                return function_type
            return function_type[:position].strip()
    raise ValueError("Clang function type has no parameter list: " + function_type)


def compiler_flags(database: Path, install: Path, windows: bool, toolkit: str | None = None) -> list[str]:
    commands = read_json(database)
    if not commands:
        raise ValueError("OCCT compilation database is empty.")
    if toolkit is None:
        entry = next((c for c in commands if "TKernel" in c.get("file", "")), commands[0])
    else:
        def owner(command):
            # Shared OpenGL/GLES sources retain TKOpenGl in their source path.
            # The actual CMake object target determines their compile context.
            outputs = ' '.join([command.get('output', ''), command.get('command', ''), *command.get('arguments', [])])
            match = re.search(r'(?:^|[/\\])CMakeFiles[/\\]([^/\\\s"]+)\.dir(?:[/\\]|$)', outputs)
            return match.group(1) if match else None
        candidates = [c for c in commands if owner(c) == toolkit or
                      (owner(c) is None and toolkit in Path(c['file'].replace('\\', '/')).parts)]
        if not candidates:
            raise ValueError('Selected toolkit has no actual compilation context: ' + toolkit)
        entry = candidates[0]
    arguments = entry.get("arguments")
    if arguments is None:
        arguments = shlex.split(entry["command"], posix=not windows)
    flags: list[str] = ["-std=c++17", "-I" + str(install / "include" / "opencascade")]
    keep_next = False
    for argument in arguments[1:]:
        if keep_next:
            flags.append(argument.strip('"'))
            keep_next = False
        elif argument in ("-I", "-D", "-isystem", "-isysroot", "-target", "--target", "-imsvc"):
            flags.append(argument)
            keep_next = True
        elif argument.startswith(("-I", "-D", "--sysroot=", "--target=", "-fms-")):
            flags.append(argument)
        elif windows and argument.startswith(("/I", "/D")) and len(argument) > 2:
            flags.append("-" + argument[1:3] + argument[3:].strip('"'))
        elif windows and argument in ("/I", "/D"):
            flags.append("-" + argument[1:])
            keep_next = True
        elif windows and argument.startswith(('/external:I', '-external:I')):
            flags += ['-isystem', argument[len('/external:I'):].strip('"')]
    if windows:
        flags += ["-fms-extensions", "-fms-compatibility", "--target=x86_64-pc-windows-msvc"]
        for path in os.environ.get("INCLUDE", "").split(";"):
            if path:
                # The production descriptor selects clang++, not clang-cl.
                # -imsvc is a clang-cl driver option; the GNU driver accepts
                # the same explicit SDK roots through -isystem.
                flags += ["-isystem", path]
    return list(dict.fromkeys(flags)) if not any(f in flags for f in ("-I", "-D", "-isystem", "-imsvc")) else flags


class AstReader:
    def __init__(self, headers: dict[str, Header], *, instance_literals: bool = False):
        self.headers = headers
        self.instance_literals = instance_literals
        self.records: dict[str, Record] = {}
        self.enums: dict[str, dict] = {}
        self.aliases: dict[str, dict] = {}
        self.scopes: dict[str, dict] = {}
        self.last_file: str | None = None
        self.locations: dict[int, str | None] = {}
        self.physical_locations: dict[int, str | None] = {}
        self.locations_ready = False
        self.anonymous_enums: dict[str, dict] = {}
        self.declaration_contexts: dict[str, tuple] = {}
        self.defined_functions: set[str] = set()
        self.excluded_declarations: list[dict] = []
        self.public_nested_records: set[str] = set()
        # Implementation closure evidence only. Inaccessible nested types never
        # enter public records, trait probes, C# ownership or API denominators.
        self.implementation_records: dict[str, dict] = {}
        self.allocation_sources: dict[str, bytes] = {}
        self.declarations_by_id: dict[str, dict] = {}

    def implementation_record(self, node: dict, owner: str, access: str, header: Header) -> None:
        if not node.get('completeDefinition') or node.get('isImplicit') or not node.get('name'):
            return
        qualified = owner + '::' + node['name']
        member_access = 'public' if node.get('tagUsed') == 'struct' else 'private'
        methods = []
        for child in node.get('inner', []):
            kind = child.get('kind')
            if kind == 'AccessSpecDecl':
                member_access = child['access']
            elif kind in ('CXXMethodDecl', 'CXXConstructorDecl', 'CXXDestructorDecl', 'CXXConversionDecl') and not child.get('isImplicit'):
                methods.append(asdict(self.method(child, member_access, qualified)))
            elif kind == 'CXXRecordDecl':
                self.implementation_record(child, qualified, member_access, header)
        self.implementation_records[qualified] = {
            'qualified_name': qualified, 'enclosing_type': owner, 'nested_access': access,
            'header': header.include, 'module': header.module, 'methods': methods,
            'scope': 'inaccessible_nested_implementation_only',
        }

    def prepare_locations(self, root: dict) -> None:
        # Clang elides repeated filenames across *all* emitted locations,
        # including macro spelling/expansion ranges and function bodies that
        # declaration extraction otherwise skips. Decode that stream before
        # applying API policy. includedFrom is an includer, never the location.
        resolved: dict[str, str] = {}

        def location(value: dict) -> str | None:
            if "spellingLoc" in value:
                location(value["spellingLoc"])
                result = location(value["expansionLoc"])
            else:
                if value.get("file"):
                    spelling = value["file"]
                    if spelling not in resolved:
                        resolved[spelling] = str(Path(spelling).resolve())
                    self.last_file = resolved[spelling]
                result = self.last_file if value else None
            self.physical_locations[id(value)] = result
            return result

        def visit(value):
            if isinstance(value, list):
                for item in value:
                    visit(item)
            elif isinstance(value, dict):
                if value.get('id') and value.get('kind')=='CXXMethodDecl' and value.get('mangledName'):
                    self.declarations_by_id[value['id']] = value
                if value.get("mangledName") and (value.get("explicitlyDefaulted") == "default" or any(
                        child.get("kind") in ("CompoundStmt", "CXXTryStmt") for child in value.get("inner", []))):
                    self.defined_functions.add(value["mangledName"])
                for key, item in value.items():
                    if key == "loc":
                        self.locations[id(value)] = location(item)
                    elif key == "range":
                        for endpoint in item.values():
                            location(endpoint)
                    elif isinstance(item, (dict, list)):
                        visit(item)

        visit(root)
        self.locations_ready = True

    def source_file(self, node: dict, inherited: str | None) -> str | None:
        return self.locations.get(id(node), inherited)

    def spelling_location(self, point: dict) -> dict | None:
        """An already decoded physical location, separate from macro expansion."""
        spelling = point.get('spellingLoc', point)
        path = self.physical_locations.get(id(spelling))
        if path is None or 'offset' not in spelling:
            return None
        return {'file': path, **{key: spelling[key] for key in ('offset', 'line', 'col', 'tokLen') if key in spelling}}

    def method(self, node: dict, access: str, owner: str) -> Method:
        kind = node["kind"]
        signature = canonical(node.get("type", {}).get("qualType", ""))
        ref_match = re.search(r'\)\s*(?:const\s*)?(?:volatile\s*)?(&&|&)(?:\s|$)', signature)
        ref_qualifier = ref_match.group(1) if ref_match else None
        result = "" if kind in ("CXXConstructorDecl", "CXXDestructorDecl") else result_type(signature)
        parameters = [
            Parameter(child.get("name", f"argument{index}"), type_name(child),
                      "<native-default>" if "init" in child else None)
            for index, child in enumerate(c for c in node.get("inner", []) if c.get("kind") == "ParmVarDecl")
        ]
        method = Method(
            name=node["name"], kind=kind, result=result, parameters=parameters,
            signature=owner + "::" + node["name"] + "(" + ",".join(p.type for p in parameters) + ")" + (" const" if ") const" in signature else "") + (' ' + ref_qualifier if ref_qualifier else ''),
            access=access, static=node.get("storageClass") == "static" or bool(self.static_redeclarations(node)) or
                kind == 'CXXMethodDecl' and node['name'] in ('operator new', 'operator new[]', 'operator delete', 'operator delete[]'),
            const=") const" in signature, abstract=node.get("pure", False),
            deleted=node.get("explicitlyDeleted", False) or node.get("isDeleted", False),
            variadic=node.get("variadic", False), explicit=node.get("explicit", False),
            native_symbol=node.get("mangledName"), definition_available=node.get("mangledName") in self.defined_functions,
            virtual_method=node.get("virtual", False) or node.get("pure", False) or any(
                child.get("kind") == "OverrideAttr" for child in node.get("inner", [])),
            ref_qualifier=ref_qualifier,
            allocation_origin=self.allocation_origin(node),
            immutable_cstring_origin=self.immutable_cstring_origin(node, result, allow_instance=self.instance_literals),
        )
        if method.immutable_cstring_origin and kind == 'CXXMethodDecl' and not method.static:
            declaration = asdict(method)
            method.immutable_cstring_origin.update(instance_literal=True, declaration={
                key: declaration[key] for key in ('signature', 'native_symbol', 'kind', 'static', 'const',
                                                  'virtual_method', 'parameters', 'ref_qualifier', 'access')})
        return method

    def static_redeclarations(self, node):
        """Recover a member definition's static modifier from actual AST redecls."""
        if not node.get('mangledName'):return []
        chain=[];seen=set();current=node
        while current and current.get('id') not in seen:
            if current.get('kind')!='CXXMethodDecl' or current.get('mangledName')!=node.get('mangledName'):
                return []
            seen.add(current.get('id'))
            chain.append({k:current[k] for k in ('id','kind','mangledName','previousDecl','storageClass') if k in current})
            if current.get('storageClass')=='static':return chain
            current=self.declarations_by_id.get(current.get('previousDecl'))
        return []

    def immutable_cstring_origin(self, node: dict, result: str, *, allow_instance: bool = False) -> dict | None:
        """Only an unconditional ASCII string-literal return, proved by AST.

        This does not infer C-string extent/encoding from a pointer type/name.
        A literal has static lifetime and a language-provided trailing zero.
        """
        if (''.join(result.split()) not in ('constchar*', 'charconst*') or not node.get('mangledName')
                or not allow_instance and node.get('kind') == 'CXXMethodDecl' and node.get('storageClass') != 'static'):
            return None
        bodies = [item for item in node.get('inner', []) if item.get('kind') == 'CompoundStmt']
        if len(bodies) != 1 or not bodies[0].get('inner'):
            return None
        statements = bodies[0]['inner']
        # OCCT RTTI emits OCCT_CHECK_BASE_CLASS before returning #Class.
        # Static assertions have no runtime action; variables/calls/branches
        # remain excluded even when followed by a literal return.
        for statement in statements[:-1]:
            if statement.get('kind') == 'NullStmt' and not statement.get('inner'):
                continue  # The RTTI check macro and its caller both end in ';'.
            declarations = statement.get('inner', [])
            if (statement.get('kind') != 'DeclStmt' or not declarations
                    or any(item.get('kind') != 'StaticAssertDecl' for item in declarations)):
                return None
        statement = statements[-1]
        if statement.get('kind') != 'ReturnStmt' or len(statement.get('inner', [])) != 1:
            return None
        expression = statement['inner'][0]
        while expression.get('kind') in ('ImplicitCastExpr', 'ParenExpr', 'ConstantExpr'):
            if len(expression.get('inner', [])) != 1:
                return None
            expression = expression['inner'][0]
        value = expression.get('value', '')
        if (expression.get('kind') != 'StringLiteral'
                or not re.fullmatch(r'(?:const\s+)?char\s*\[\d+\]', expression.get('type', {}).get('qualType', ''))
                or not re.fullmatch(r'"[\x20-\x21\x23-\x5B\x5D-\x7E]*"', value)):
            return None
        begin = self.spelling_location(node.get('range', {}).get('begin', {}))
        end = self.spelling_location(node.get('range', {}).get('end', {}))
        if begin is None or end is None or begin['file'] != end['file'] or Path(begin['file']).name.startswith('<'):
            return None
        data = Path(begin['file']).read_bytes()
        start, stop = begin['offset'], end['offset'] + end.get('tokLen', 0)
        if not 0 <= start < stop <= len(data):
            raise ValueError('String literal method AST range is outside its physical header')
        return {'header': begin['file'], 'header_sha256': hashlib.sha256(data).hexdigest().upper(),
                'begin': start, 'end': stop, 'body_sha256': hashlib.sha256(data[start:stop]).hexdigest().upper(),
                'literal_ascii': value[1:-1], 'proof': 'single_unconditional_ASCII_StringLiteral_return',
                'function_type': canonical(node.get('type', {}).get('qualType', ''))}

    def allocation_origin(self, node: dict) -> dict | None:
        """Retain original AST macro ranges; policy separately qualifies the family.

        Filename/signature equality alone cannot distinguish OCCT's allocator
        macros from custom class allocation functions with different semantics.
        """
        if node.get('name') not in ('operator new', 'operator new[]', 'operator delete', 'operator delete[]'):
            return None
        points = {'name': self.spelling_location(node.get('loc', {})),
                  **{key: self.spelling_location(node.get('range', {}).get(key, {})) for key in ('begin', 'end')}}
        if any(point is None for point in points.values()):
            return None
        paths = {point['file'] for point in points.values()}
        if len(paths) != 1:
            return None
        path = paths.pop()
        if Path(path).name not in ('Standard_DefineAlloc.hxx', 'NCollection_DefineAlloc.hxx'):
            return None  # Custom functions remain pending a distinct contract.
        if path not in self.allocation_sources:
            self.allocation_sources[path] = Path(path).read_bytes()
        data = self.allocation_sources[path]
        begin, end = points['begin']['offset'], points['end']['offset'] + points['end'].get('tokLen', 0)
        if not 0 <= begin < end <= len(data):
            raise ValueError('Allocation AST range is outside its physical header')
        return {'header': path, 'header_sha256': hashlib.sha256(data).hexdigest().upper(),
                'points': points, 'body_sha256': hashlib.sha256(data[begin:end]).hexdigest().upper(),
                'function_type': canonical(node.get('type', {}).get('qualType', '')),
                'has_body': any(child.get('kind') == 'CompoundStmt' for child in node.get('inner', []))}

    def read_record(self, node: dict, scope: tuple, path: str | None, nested: bool, template: bool,
                    header: Header, qualified: str | None = None) -> Record:
        name = node["name"]
        children = node.get("inner", [])
        qualified = qualified or "::".join((*scope, name))
        access = "public" if node.get("tagUsed") == "struct" else "private"
        definition = node.get("definitionData", {})
        record = Record(
            name, qualified, header.include, header.module,
            bases=[canonical(b["type"].get("desugaredQualType", b["type"]["qualType"])) for b in node.get("bases", []) if b.get("access", "public") == "public"],
            abstract=definition.get("isAbstract", False), template=template, nested=nested,
            nested_public=nested and qualified in self.public_nested_records,
            storage_complete=True,
            storage_bases=[canonical(b['type'].get('desugaredQualType', b['type']['qualType'])) for b in node.get('bases', [])],
            # needsOverloadResolution changes as a TU instantiates uses;
            # it is not a declaration of deleted/inaccessible copying.
            # The subsequent real type-traits probe supplies the result.
            copyable=True,
        )
        for child in children:
            child_kind = child.get("kind")
            if child_kind == 'FieldDecl':
                if child.get('name'):
                    record.storage_fields.append(Field(child['name'], type_name(child), bitfield=bool(child.get('isBitfield'))))
                else:
                    record.storage_complete = False  # Anonymous aggregate storage has no named field identity.
            if child.get("name") and not child.get("isImplicit") and child_kind in (
                    "UsingDecl", "FieldDecl", "VarDecl", "EnumDecl", "CXXRecordDecl", "TypedefDecl", "TypeAliasDecl"):
                record.hidden_names.append(child["name"].rsplit("::", 1)[-1])
            if child_kind == "EnumDecl" and not child.get("scopedEnumTag"):
                record.hidden_names.extend(item["name"] for item in child.get("inner", [])
                                           if item.get("kind") == "EnumConstantDecl" and item.get("name"))
            if child_kind == "AccessSpecDecl":
                access = child["access"]
            elif child_kind in ("CXXMethodDecl", "CXXConstructorDecl", "CXXDestructorDecl", "CXXConversionDecl") and not child.get("isImplicit"):
                method = self.method(child, access, qualified)
                record.methods.append(method)
                if child_kind == "CXXDestructorDecl" and (access != "public" or method.deleted):
                    record.public_destructor = False
                if child_kind == "CXXConstructorDecl" and len(method.parameters) == 1 and re.sub(r"\b(const|volatile)\b", "", method.parameters[0].type).replace("&", "").strip() in (qualified, name) and (access != "public" or method.deleted):
                    record.copyable = False
            elif child_kind in ('FieldDecl', 'VarDecl') and access == 'public' and child.get('name'):
                record.fields.append(child['name'])
                static = child_kind == 'VarDecl'
                record.field_declarations.append(Field(child['name'], type_name(child), static=static,
                    bitfield=bool(child.get('isBitfield')),
                    definition_available=not static or bool(child.get('constexpr') or child.get('inline')),
                    native_symbol=child.get('mangledName')))
            elif child_kind == "UsingDecl" and access == "public":
                record.public_using.append(child["name"])
            elif child_kind == "FunctionTemplateDecl":
                for declaration in child.get("inner", []):
                    if declaration.get("kind") in ("CXXMethodDecl", "CXXConstructorDecl") and not any(item.get("kind") == "TemplateArgument" for item in declaration.get("inner", [])):
                        method = self.method(declaration, access, qualified)
                        method.template = True
                        record.methods.append(method)
            elif child_kind in ("CXXRecordDecl", "EnumDecl", "TypedefDecl", "TypeAliasDecl"):
                if access == "public":
                    if child_kind == 'CXXRecordDecl' and child.get('name') and (not nested or record.nested_public):
                        self.public_nested_records.add(qualified + '::' + child['name'])
                    self.walk(child, tuple(qualified.split("::")), path, True, template)
                elif child_kind == 'CXXRecordDecl':
                    self.implementation_record(child, qualified, access, header)
        record.hidden_names = sorted(set(record.hidden_names))
        self.records[qualified] = record
        return record

    def walk(self, node: dict, scope: tuple[str, ...] = (), inherited: str | None = None, nested: bool = False, template: bool = False) -> None:
        if not self.locations_ready:
            self.prepare_locations(node)
        path = self.source_file(node, inherited)
        kind = node.get("kind", "")
        name = node.get("name", "")
        children = node.get("inner", [])
        parent = self.declaration_contexts.get(node.get('parentDeclContextId'))
        if parent:
            scope, nested, template = parent
        if kind in ('CXXRecordDecl', 'NamespaceDecl') and (name or kind == 'NamespaceDecl') and node.get('id'):
            self.declaration_contexts[node['id']] = (scope + (name or '(anonymous namespace)',), nested or kind == 'CXXRecordDecl', template)
        if kind in ('CXXMethodDecl', 'CXXConstructorDecl', 'CXXDestructorDecl', 'CXXConversionDecl'):
            # Class declarations already own these members. An out-of-line
            # definition must not promote its local records to namespace scope.
            return
        if kind == "NamespaceDecl":
            for child in children:
                self.walk(child, scope + (name or '(anonymous namespace)',), path, nested, template)
            return
        if kind in ("ClassTemplateSpecializationDecl", "ClassTemplatePartialSpecializationDecl"):
            # Instantiations nested below a primary template are use-site
            # artifacts, not new declarations in its enclosing namespace.
            return
        if kind in ("ClassTemplateDecl", "FunctionTemplateDecl"):
            for child in children:
                if any(item.get("kind") == "TemplateArgument" for item in child.get("inner", [])):
                    continue
                self.walk(child, scope, path, nested, True)
            return
        header = self.headers.get(path or "")
        if header and '(anonymous namespace)' in scope and name and kind in (
                'CXXRecordDecl', 'EnumDecl', 'TypedefDecl', 'TypeAliasDecl', 'FunctionDecl'):
            # Anonymous-namespace identities belong to a translation unit. Their
            # mangled symbols deliberately differ between batches; never merge
            # them with public types having the same unqualified spelling.
            if not node.get('isImplicit') and (kind != 'CXXRecordDecl' or node.get('completeDefinition')):
                identity = '::'.join((header.include, *scope, name))
                if kind == 'FunctionDecl':
                    identity += ' ' + canonical(node.get('type', {}).get('qualType', ''))
                self.excluded_declarations.append({
                    'kind': 'internal_declaration', 'identity': identity, 'owner': header.module,
                    'header': header.include, 'ast_kind': kind,
                    'reason': 'anonymous namespace has translation-unit-local identity, outside the public API candidate set'})
            return
        if kind == "CXXRecordDecl" and node.get("completeDefinition") and not node.get("isImplicit") and name and header:
            self.read_record(node, scope, path, nested, template, header)
            return
        if header and kind == "EnumDecl" and not name:
            if node.get('id'):
                self.anonymous_enums[node['id']] = node
            return
        if header and kind == "EnumDecl" and name:
            qualified = "::".join((*scope, name))
            members: list[dict] = []
            next_value = 0
            for child in children:
                if child.get("kind") != "EnumConstantDecl":
                    continue
                stack = list(child.get("inner", []))
                while stack:
                    expression = stack.pop()
                    if expression.get("kind") == "ConstantExpr" and "value" in expression:
                        literal = expression['value']
                        next_value = {'true': 1, 'false': 0}[literal] if literal in ('true', 'false') else int(literal, 0)
                        break
                    stack += expression.get("inner", [])
                members.append({"name": child["name"], "value": next_value})
                next_value += 1
            underlying = node.get("fixedUnderlyingType")
            self.enums[qualified] = {"name": qualified, "header": header.include, "module": header.module, "nested": nested,
                                     "template": template,
                                     "anonymous_typedef": bool(node.get('anonymous_typedef')),
                                     "scoped": node.get("scopedEnumTag") is not None,
                                     "fixed_underlying_type": canonical(underlying.get("desugaredQualType", underlying["qualType"])) if underlying else None,
                                     "members": members}
            return
        if header and kind in ("TypedefDecl", "TypeAliasDecl") and name:
            qualified = "::".join((*scope, name))
            target = type_name(node)
            # Clang links `typedef enum { ... } Name` to its anonymous tag by
            # declaration ID. The typedef supplies the enum's C++ identity;
            # it is not a recursively defined alias with the same spelling.
            owned = next((child.get('decl', {}) for child in children
                          if child.get('kind') == 'EnumType' and child.get('isTagOwned')), None)
            if owned and owned.get('id') in self.anonymous_enums:
                self.walk({**self.anonymous_enums[owned['id']], 'name': name, 'anonymous_typedef': True}, scope, path, nested, template)
                target = qualified
            merge_alias(self.aliases, {"name": qualified, "type": target, "header": header.include,
                                       "module": header.module, "nested": nested})
            return
        if header and kind == "FunctionDecl" and name and not node.get("isImplicit"):
            namespace = "::".join(scope)
            key = header.module + ":" + (namespace or "__global")
            target = self.scopes.setdefault(key, {"name": namespace, "module": header.module, "headers": [], "methods": []})
            if target["module"] != header.module:
                raise ValueError(f"Namespace spans product modules and needs an explicit owner: {namespace}")
            if header.include not in target["headers"]:
                target["headers"].append(header.include)
            method = self.method(node, "public", namespace)
            method.template = template
            if method.signature not in {m["signature"] for m in target["methods"]}:
                target["methods"].append(asdict(method))
            return
        for child in children:
            self.walk(child, scope, path, nested, template)


def merge_alias(aliases: dict[str, dict], item: dict) -> None:
    """C++ permits repeated identical aliases, including in consumer headers.

    Aliases do not own generated proxies. Retain every declaration site while
    using a stable representative for display; differing targets remain fatal.
    """
    name = item["name"]
    previous = aliases.get(name)
    sites = list(item.get("declarations", [{"header": item["header"], "module": item["module"]}]))
    if previous:
        if any(previous[key] != item[key] for key in ("name", "type", "nested")):
            raise ValueError("Conflicting AST alias definitions: " + name)
        sites += previous.get("declarations", [{"header": previous["header"], "module": previous["module"]}])
    sites = sorted({(site["header"], site["module"]) for site in sites},
                   key=lambda site: (Path(site[0]).stem != name.rsplit("::", 1)[-1], *site))
    aliases[name] = {**item, "header": sites[0][0], "module": sites[0][1],
                     "declarations": [{"header": header, "module": module} for header, module in sites]}


DELAYED_BODY_KEYS = ('body_sha256', 'has_body')


def reconcile_delayed_allocation_bodies(previous: dict, item: dict) -> dict | None:
    """Merge two views of one record that differ only by an unparsed allocator body.

    Clang in MSVC mode delays parsing of class-template member bodies, so a TU
    that never instantiates the template records operator new/delete from the
    OCCT allocation macros as a declaration (range ending at ')', no body),
    while another TU records the same declaration with its body. Everything else,
    including the header hash, name and begin locations and function type, must
    be identical; the body-carrying view is kept. Any other difference remains a
    conflict.
    """
    if {k: v for k, v in previous.items() if k != 'methods'} != {k: v for k, v in item.items() if k != 'methods'}:
        return None
    if len(previous.get('methods', [])) != len(item.get('methods', [])):
        return None
    merged, changed = [], False
    for left, right in zip(previous['methods'], item['methods']):
        if left == right:
            merged.append(left)
            continue
        if {k: v for k, v in left.items() if k != 'allocation_origin'} != {k: v for k, v in right.items() if k != 'allocation_origin'}:
            return None
        a, b = left.get('allocation_origin'), right.get('allocation_origin')
        if not a or not b or bool(a.get('has_body')) == bool(b.get('has_body')):
            return None
        stable = lambda origin: {**{k: v for k, v in origin.items() if k not in DELAYED_BODY_KEYS + ('points',)},
                                 'points': {k: v for k, v in origin['points'].items() if k != 'end'}}
        if stable(a) != stable(b):
            return None
        merged.append(left if a.get('has_body') else right)
        changed = True
    return {**previous, 'methods': merged} if changed else None


def merge_fragments(fragments: list[dict]) -> tuple[dict, dict, dict, dict, list[dict]]:
    records, enums, aliases, scopes, conflicts = {}, {}, {}, {}, []
    for fragment in sorted(fragments, key=lambda f: f["header"]["include"]):
        for category, target, field in (("records", records, "qualified_name"), ("enums", enums, "name"), ("aliases", aliases, "name")):
            for item in fragment[category]:
                previous = target.get(item[field])
                if category == "aliases":
                    try:
                        merge_alias(aliases, item)
                    except ValueError as error:
                        conflicts.append({"category": category, "identity": item[field], "reason": str(error),
                                          "first": previous, "second": item})
                elif previous and previous != item:
                    reconciled = reconcile_delayed_allocation_bodies(previous, item) if category == "records" else None
                    if reconciled is not None:
                        target[item[field]] = reconciled
                    else:
                        conflicts.append({"category": category, "identity": item[field],
                                          "first": previous, "second": item})
                else:
                    target[item[field]] = item
        for scope in fragment["scopes"]:
            key = scope["module"] + ":" + scope["name"]
            if key not in scopes:
                scopes[key] = {**scope, "methods": list(scope["methods"]), "headers": sorted(scope["headers"])}
            else:
                existing = {m["signature"] for m in scopes[key]["methods"]}
                scopes[key]["methods"] += [m for m in scope["methods"] if m["signature"] not in existing]
                scopes[key]["headers"] = sorted(set(scopes[key]["headers"] + scope["headers"]))
    return records, enums, aliases, scopes, conflicts


def index_one(header: Header, headers: dict[str, Header], clang: str, flags: list[str], output: Path) -> dict:
    return index_batch([header], headers, clang, flags, output)


def merge_implementation_records(fragments: list[dict]) -> dict:
    records = {}
    for fragment in fragments:
        for item in fragment.get('implementation_records', []):
            name = item['qualified_name']
            if name in records and records[name] != item:
                raise ValueError('Conflicting inaccessible implementation declarations: ' + name)
            records[name] = item
    return records


def header_batches(headers: list[Header], size: int = 32) -> list[list[Header]]:
    """Every discovered header is included; grouping only shares parsing work."""
    groups = {}
    for header in sorted(headers, key=lambda item: (item.module, item.toolkit, item.package, item.include)):
        groups.setdefault((header.module, header.toolkit, header.package), []).append(header)
    return [group[offset:offset + size] for group in groups.values() for offset in range(0, len(group), size)]


class ClangSyntaxError(RuntimeError):
    """A compiler failure, distinct from malformed output or reader failures."""


def index_with_fallback(batch: list[Header], headers: dict[str, Header], clang: str,
                        flags: list[str], output: Path, replay=None, context=None) -> list[dict]:
    try:
        return [index_batch(batch, headers, clang, flags, output, replay, context)]
    except ClangSyntaxError as error:
        if len(batch) == 1:
            raise
        # Independent public headers may introduce names that change another
        # header's unqualified lookup. Keep the failed combined TU and parse
        # every input on its own; never silently drop the affected headers.
        key = hashlib.sha256("\n".join(h.include for h in batch).encode("utf-8")).hexdigest()[:16]
        report = {"status": "retrying_individual_headers", "group_error": str(error),
                  "headers": [h.include for h in batch], "individual_results": []}
        path = output / "translation-units" / key / "fallback.json"
        write_json(path, report)
        fragments, failures = [], []
        for header in batch:
            try:
                fragments.append(index_batch([header], headers, clang, flags, output, context=context))
                report["individual_results"].append({"header": header.include, "status": "indexed"})
            except Exception as individual_error:
                failures.append(str(individual_error))
                report["individual_results"].append({"header": header.include, "status": "failed", "error": str(individual_error)})
            write_json(path, report)
        report["status"] = "failed" if failures else "recovered_all_headers_individually"
        write_json(path, report)
        if failures:
            raise ClangSyntaxError("Individual header retries failed: " + "; ".join(failures)) from error
        return fragments


def index_batch(batch: list[Header], headers: dict[str, Header], clang: str, flags: list[str], output: Path, replay=None, context=None) -> dict:
    key = hashlib.sha256("\n".join(h.include for h in batch).encode("utf-8")).hexdigest()[:16]
    directory = output / "translation-units" / key
    directory.mkdir(parents=True, exist_ok=True)
    translation_unit = directory / "index.cxx"
    translation_unit.write_text("".join(f'#include "{name}"\n' for name in ordered_headers([h.include for h in batch], context or {})), encoding="utf-8")
    ast = directory / "ast.json.gz"
    arguments = [clang, *flags, "-fsyntax-only", "-fno-color-diagnostics", "-Xclang", "-ast-dump=json", str(translation_unit)]
    reused = replay is not None and replay.copy(key, arguments, ast, directory, batch)
    # Retain the exact AST bytes in a compressed stream. Unlike dropping dumps,
    # this keeps failures inspectable without terabytes of repeated system ASTs.
    if not reused:
        with ast.open("wb") as raw, gzip.GzipFile(filename="", mode="wb", fileobj=raw, compresslevel=1, mtime=0) as compressed, (directory / "diagnostics.log").open("wb") as stderr:
            with subprocess.Popen(arguments, stdout=subprocess.PIPE, stderr=stderr) as process:
                try:
                    for block in iter(lambda: process.stdout.read(1024 * 1024), b""):
                        compressed.write(block)
                    process.wait()
                except BaseException:
                    process.kill()
                    process.wait()
                    raise
        write_json(directory / "command.json", {"command": arguments, "exit_code": process.returncode, "headers": [h.__dict__ for h in batch], "cwd": str(Path.cwd()), "status": "indexed" if process.returncode == 0 else "failed", "ast": ast.name, "ast_sha256": sha256(ast)})
        if process.returncode:
            raise ClangSyntaxError(f"Clang could not index batch beginning with {batch[0].include}; see {directory / 'diagnostics.log'}")
    reader = AstReader(replay.headers if reused else headers, instance_literals=True)
    with gzip.open(ast, "rt", encoding="utf-8") as stream:
        reader.walk(json.load(stream))
    # AST dumps are large and reproducible; structured declarations and diagnostics are the durable inputs.
    result = {"records": [r.json() for r in reader.records.values()], "enums": list(reader.enums.values()), "aliases": list(reader.aliases.values()), "scopes": list(reader.scopes.values()), "excluded_declarations": reader.excluded_declarations, "implementation_records": list(reader.implementation_records.values()), "header": batch[0].__dict__, "headers": [h.__dict__ for h in batch]}
    if reused:
        replay.relocate_origins(result['records'] + result['implementation_records'])
        replay.relocate_anonymous_types([result[name] for name in ('records', 'enums', 'aliases', 'scopes', 'excluded_declarations', 'implementation_records')])
    from .canonical_types import canonical_results
    canonical_results(clang, translation_unit, flags, headers, result['records'], result['scopes'], directory)
    write_json(directory / "declarations.json", result)
    return result


def read_constant_values(ast: dict, namespace: str) -> dict[str, int]:
    """Read Clang-evaluated enumerators in one exact probe namespace."""
    values = {}
    def visit(node, inside=False):
        inside = inside or node.get("kind") == "NamespaceDecl" and node.get("name") == namespace
        if inside and node.get("kind") == "EnumConstantDecl":
            pending = list(node.get("inner", []))
            while pending:
                expression = pending.pop()
                if expression.get("kind") == "ConstantExpr" and "value" in expression:
                    literal = expression["value"]
                    value = {"true": 1, "false": 0}[literal] if literal in ("true", "false") else int(literal, 0)
                    if node["name"] in values:
                        raise ValueError("Invalid or duplicate evaluated C++ trait: " + node["name"])
                    values[node["name"]] = value
                    break
                pending.extend(expression.get("inner", []))
        for child in node.get("inner", []):
            visit(child, inside)
    visit(ast)
    return values


def read_trait_values(ast: dict, namespace: str) -> dict[str, bool]:
    """Read boolean traits, never infer C++ accessibility or deletion."""
    values = read_constant_values(ast, namespace)
    if any(value not in (0, 1) for value in values.values()):
        raise ValueError('Invalid evaluated C++ trait: expected a boolean')
    return {key: bool(value) for key, value in values.items()}


def context_batches(subjects: list[dict], flags: list[str], flags_by_header: dict | None = None, size=64):
    groups = {}
    for row in subjects:
        chosen = tuple(flags_by_header[row['header']]) if flags_by_header is not None else tuple(flags)
        groups.setdefault(chosen, []).append(row)
    return [(group[offset:offset + size], list(chosen)) for chosen, group in groups.items()
            for offset in range(0, len(group), size)]


def probe_value_copies(records: dict[str, dict], clang: str, flags: list[str], output: Path, context=None,
                       flags_by_header: dict | None = None) -> dict:
    """Instantiate copy bodies; std::is_copy_constructible checks declarations only."""
    transients = {name for name, row in records.items() if row.get("transient") or name == "Standard_Transient"}
    while True:
        expanded = transients | {name for name, row in records.items() if any(base in transients for base in row["bases"])}
        if expanded == transients:
            break
        transients = expanded
    subjects = [row for name, row in sorted(records.items()) if name not in transients and not row["template"]
                and (not row['nested'] or row.get('nested_public')) and not row["abstract"] and row["copyable"]
                and row["public_destructor"] and row["heap_deletable"]]
    report = {"status": "started", "verified": [], "rejected": [], "attempts": [], "header_failures": []}
    report_path = output / "copy-traits.json"

    def compile_batch(batch, label, chosen_flags, copy=True):
        directory = output / "copy-traits" / label
        directory.mkdir(parents=True, exist_ok=False)
        source = directory / "copy.cxx"
        lines = [f"#include <{header}>" for header in ordered_headers(sorted({row["header"] for row in batch}), context or {})]
        if copy:
            lines += [f"void OcctCopy_{position}(const ::{row['qualified_name']}& source) {{ "
                      f"auto* copy = new ::{row['qualified_name']}(source); delete copy; }}" for position, row in enumerate(batch)]
        source.write_text("\n".join(lines) + "\n", encoding="utf-8")
        command = [clang, *chosen_flags, "-fsyntax-only", "-fno-color-diagnostics", str(source)]
        log = directory / "diagnostics.log"
        with log.open("wb") as stream:
            process = subprocess.run(command, stdout=stream, stderr=subprocess.STDOUT, check=False)
        row = {"command": command, "exit_code": process.returncode, "subjects": [r["qualified_name"] for r in batch],
               "kind": "copy_body" if copy else "headers_only_control", "diagnostics": str(log), "cwd": str(Path.cwd())}
        write_json(directory / "command.json", row)
        report["attempts"].append(row)
        write_json(report_path, report)
        return process.returncode == 0, log

    def verify(batch, label, chosen_flags):
        passed, log = compile_batch(batch, label, chosen_flags)
        if passed:
            report["verified"].extend(row["qualified_name"] for row in batch)
        elif len(batch) > 1:
            midpoint = len(batch) // 2
            verify(batch[:midpoint], label + "-L", chosen_flags)
            verify(batch[midpoint:], label + "-R", chosen_flags)
        else:
            control, _ = compile_batch(batch, label + "-control", chosen_flags, copy=False)
            if not control:
                report['header_failures'].append({'type': batch[0]['qualified_name'], 'diagnostics': str(log)})
                return  # Continue independent subjects, but fail the complete stage below.
            batch[0]["copyable"] = False
            report["rejected"].append({"type": batch[0]["qualified_name"], "diagnostics": str(log),
                                       "reason": "declared copy constructor fails when its body is instantiated"})

    try:
        for number, (batch, chosen_flags) in enumerate(context_batches(subjects, flags, flags_by_header)):
            verify(batch, str(number), chosen_flags)
        if report['header_failures']:
            raise RuntimeError("Copy probe header/environment control failed; do not infer noncopyability: "
                               + "; ".join(row['diagnostics'] for row in report['header_failures']))
        report["status"] = "copy_bodies_verified_with_explicit_rejections"
    except BaseException:
        report["status"] = "failed"
        raise
    finally:
        write_json(report_path, report)
    return report


def probe_traits(records: dict[str, dict], clang: str, flags: list[str], output: Path, context=None,
                 flags_by_header: dict | None = None, subject_validator=None) -> dict:
    """Let the same Clang configuration decide implicit constructor/copy access."""
    selected = [records[name] for name in sorted(records) if not records[name]["template"]
                and (not records[name]['nested'] or records[name].get('nested_public'))]
    traits = {}
    failures = []
    for number, (batch, chosen_flags) in enumerate(context_batches(selected, flags, flags_by_header)):
        directory = output / "type-traits" / str(number)
        directory.mkdir(parents=True, exist_ok=True)
        namespace = "OCCTWrapperIndexedTraits_" + str(number * 64)
        lines = ["#include <type_traits>", "#include <utility>",
                 *[f'#include <{name}>' for name in ordered_headers(sorted({row["header"] for row in batch}), context or {})],
                 f"namespace {namespace} {{",
                 "template<class T, class = void> struct CanDelete : std::false_type {};",
                 "template<class T> struct CanDelete<T, std::void_t<decltype(delete std::declval<T*>())>> : std::true_type {};",
                 "enum Values {"]
        for position, row in enumerate(batch):
            name = row["qualified_name"]
            from .concrete_templates import valid_subject
            if not (subject_validator or valid_subject)(row):
                raise ValueError("Unsupported C++ trait subject identity: " + name)
            for prefix, trait in (("default", "is_default_constructible"), ("copy", "is_copy_constructible"),
                                  ("destroy", "is_destructible"), ('assign', 'is_copy_assignable'),
                                  ('nothrow_destroy', 'is_nothrow_destructible')):
                lines.append(f"{prefix}_{position} = std::{trait}<::{name}>::value,")
            lines.append(f"delete_{position} = CanDelete<::{name}>::value,")
        lines += ["}; }"]
        source, ast_path = directory / "traits.cxx", directory / "ast.json"
        source.write_text("\n".join(lines) + "\n", encoding="utf-8")
        arguments = [clang, *chosen_flags, "-fsyntax-only", "-fno-color-diagnostics", "-Xclang", "-ast-dump=json",
                     "-Xclang", "-ast-dump-filter", "-Xclang", namespace, str(source)]
        with ast_path.open("wb") as stdout, (directory / "diagnostics.log").open("wb") as stderr:
            process = subprocess.run(arguments, stdout=stdout, stderr=stderr, check=False)
        write_json(directory / "command.json", {"command": arguments, "exit_code": process.returncode,
                                                "subjects": [row["qualified_name"] for row in batch], "cwd": str(Path.cwd())})
        if process.returncode:
            failures.append({'batch': number, 'diagnostics': str(directory / 'diagnostics.log'),
                             'subjects': [row['qualified_name'] for row in batch]})
            continue
        values = read_trait_values(read_json(ast_path), namespace)
        expected = {f"{prefix}_{position}" for prefix in ("default", "copy", "destroy", "delete", 'assign', 'nothrow_destroy') for position in range(len(batch))}
        if set(values) != expected:
            raise ValueError("Clang traits omitted expected evaluated results.")
        for position, row in enumerate(batch):
            observed = {"default_constructible": values[f"default_{position}"], "copyable": values[f"copy_{position}"],
                        "public_destructor": values[f"destroy_{position}"], "heap_deletable": values[f"delete_{position}"],
                        'copy_assignable':values[f'assign_{position}'], 'nothrow_destructible':values[f'nothrow_destroy_{position}']}
            row.update(observed)
            row['traits_measured'] = True
            traits[row["qualified_name"]] = observed
    copies = None
    if not failures:
        try:
            copies = probe_value_copies(records, clang, flags, output, context, flags_by_header)
            for rejected in copies["rejected"]:
                observed = traits[rejected["type"]]
                observed["declared_copy_constructible"] = observed["copyable"]
                observed["copyable"] = False
        except Exception as error:
            failures.append({"copy_probe": str(error)})
    report = {"status": "failed" if failures else "clang_traits_observed_not_swig_generated", "types": traits, "failures": failures,
              "copy_instantiation": copies}
    write_json(output / "type-traits.json", report)
    if failures:
        raise RuntimeError(f"Clang type traits failed in {len(failures)} batches; see {output / 'type-traits.json'}")
    return report


def probe_enum_storage(enums: dict[str, dict], clang: str, flags: list[str], output: Path, context=None,
                       flags_by_header: dict | None = None) -> dict:
    """Measure concrete enum storage with the actual header compilation context."""
    selected = [enums[name] for name in sorted(enums) if not enums[name].get('template')]
    measurements, failures = {}, []
    for number, (batch, chosen_flags) in enumerate(context_batches(selected, flags, flags_by_header)):
        directory = output / 'enum-storage' / str(number)
        directory.mkdir(parents=True, exist_ok=False)
        namespace = 'OCCTWrapperEnumStorage_' + str(number)
        lines = ['#include <type_traits>',
                 *[f'#include <{name}>' for name in ordered_headers(sorted({row['header'] for row in batch}), context or {})],
                 f'namespace {namespace} {{ enum Values {{']
        for position, row in enumerate(batch):
            name = row['name']
            if not re.fullmatch(r'[A-Za-z_]\w*(?:::[A-Za-z_]\w*)*', name):
                raise ValueError('Unsupported enum probe identity: ' + name)
            for bits in (8, 16, 32, 64, 128):
                lines.append(f'bits{bits}_{position} = (sizeof(::{name}) * 8 == {bits}),')
            lines.append(f'signed_{position} = std::is_signed<std::underlying_type_t<::{name}>>::value,')
        lines += ['}; enum class NativeConstants : unsigned long long {']
        for position, row in enumerate(batch):
            for member_index, member in enumerate(row['members']):
                lines.append(f"member_{position}_{member_index} = static_cast<unsigned long long>(::{row['name']}::{member['name']}),")
        lines += ['}; }']
        source, ast = directory/'storage.cxx', directory/'ast.json'
        source.write_text('\n'.join(lines)+'\n', encoding='utf-8')
        command = [clang, *chosen_flags, '-fsyntax-only', '-fno-color-diagnostics', '-Xclang', '-ast-dump=json',
                   '-Xclang', '-ast-dump-filter', '-Xclang', namespace, str(source)]
        with ast.open('wb') as stdout, (directory/'diagnostics.log').open('wb') as stderr:
            process = subprocess.run(command, stdout=stdout, stderr=stderr, check=False)
        write_json(directory/'command.json', {'command': command, 'exit_code': process.returncode,
                                              'subjects': [row['name'] for row in batch], 'cwd': str(Path.cwd())})
        if process.returncode:
            failures.append({'batch': number, 'diagnostics': str(directory/'diagnostics.log')})
            continue
        values = read_constant_values(read_json(ast), namespace)
        expected = {f'{prefix}_{position}' for position in range(len(batch))
                    for prefix in ('bits8','bits16','bits32','bits64','bits128','signed')}
        expected |= {f'member_{position}_{member_index}' for position, row in enumerate(batch)
                     for member_index in range(len(row['members']))}
        if set(values) != expected:
            raise ValueError('Clang enum storage omitted expected evaluated results.')
        if any(value not in (0,1) for key, value in values.items() if not key.startswith('member_')):
            raise ValueError('Clang enum storage traits must be boolean.')
        for position, row in enumerate(batch):
            sizes = [bits for bits in (8,16,32,64,128) if values[f'bits{bits}_{position}']]
            if len(sizes) != 1:
                raise ValueError('Unmeasured or conflicting enum storage width: ' + row['name'])
            observed = {'bits': sizes[0], 'signed': bool(values[f'signed_{position}']),
                        'evidence': str(directory/'command.json')}
            if sizes[0] <= 64:
                evaluations = []
                for member_index, member in enumerate(row['members']):
                    encoded = values[f'member_{position}_{member_index}']
                    native_value = encoded & ((1 << sizes[0]) - 1)
                    if observed['signed'] and native_value >= (1 << (sizes[0]-1)):
                        native_value -= 1 << sizes[0]
                    evaluations.append({'name': member['name'], 'indexed_value': member['value'], 'native_value': native_value})
                    member['value'] = native_value
                row['member_evaluations'] = evaluations
            row['measured_abi'] = observed
            measurements[row['name']] = observed
    report = {'status': 'failed' if failures else 'clang_enum_storage_observed_not_native_compiled',
              'types': measurements, 'failures': failures,
              'pending_templates': [row['name'] for row in enums.values() if row.get('template')]}
    write_json(output/'enum-storage.json', report)
    if failures:
        raise RuntimeError(f'Clang enum storage failed in {len(failures)} batches; see enum-storage.json')
    return report



def post_index_probes(workspace: Path, config: dict, discovery: dict, result: dict, clang: str,
                      output: Path, failures: list[str]) -> list[str]:
    """Compiler probes that need the merged index; run in order, each only while nothing failed.

    Shared by build_index and the linux-x64 post-index diagnostic so both execute the same code.
    """
    if not failures and config.get('standard_exception_support'):
        try:
            from .support_bases import probe as probe_support_base
            result['external_support_bases'] = [probe_support_base(workspace, config, result['toolkit_flags']['TKernel'], clang,
                                                                   output/'standard-exception-support')]
        except Exception as error:
            failures.append(str(error))
            result.update(status='failed', failures=sorted(failures))
    if not failures and config.get('exception_cstring_returns'):
        try:
            from .exception_cstrings import probe as probe_exception_cstrings
            result['exception_cstring_literals'] = probe_exception_cstrings(workspace, config, discovery, result, clang,
                                                                           output/'exception-cstrings')
        except Exception as error:
            failures.append(str(error))
            result.update(status='failed', failures=sorted(failures))
    if not failures and config.get('preserve_native_overloads'):
        try:
            from .overload_defaults import probe as probe_overload_defaults
            result['overload_default_arguments'] = probe_overload_defaults(workspace, config, discovery, result, clang,
                                                                          output/'overload-defaults')
        except Exception as error:
            failures.append(str(error))
            result.update(status='failed', failures=sorted(failures))
    if not failures and config.get('canonical_container_aliases'):
        try:
            from .container_aliases import probe as probe_container_aliases
            result['container_type_aliases']=probe_container_aliases(config,result,clang,output/'container-aliases')
        except Exception as error:
            failures.append(str(error))
            result.update(status='failed',failures=sorted(failures))
    if not failures and config.get('owned_cstring_returns'):
        try:
            from .owned_cstring_probe import probe as probe_owned_cstrings
            result['owned_cstring_returns'] = probe_owned_cstrings(workspace, config, discovery, result, clang,
                                                                  output/'owned-cstrings', bindings=output)
        except Exception as error:
            failures.append(str(error))
            result.update(status='failed', failures=sorted(failures))
    if not failures and config.get('literal_cstring_returns'):
        try:
            from .owned_cstring_probe import probe as probe_cstring_sources
            from .literal_cstrings import candidates as literal_candidates, observation as literal_observation
            result['literal_cstring_returns'] = probe_cstring_sources(workspace, config, discovery, result, clang,
                output/'literal-cstrings', bindings=output, candidate_factory=literal_candidates, observer=literal_observation, category='literal')
        except Exception as error:
            failures.append(str(error))
            result.update(status='failed', failures=sorted(failures))
    if not failures and config.get('stream_alias_captures'):
        try:
            from .owned_cstring_probe import probe as probe_return_sources
            from .stream_aliases import candidates as stream_candidates, observation as stream_observation
            result['stream_alias_captures']=probe_return_sources(workspace,config,discovery,result,clang,
                output/'stream-aliases',bindings=output,candidate_factory=stream_candidates,observer=stream_observation,category='stream_alias')
        except Exception as error:
            failures.append(str(error))
            result.update(status='failed',failures=sorted(failures))
    if not failures and config.get('native_memory_streams'):
        try:
            from .owned_cstring_probe import probe as probe_stream_arguments
            from .stream_arguments import candidates as stream_candidates, observation as stream_observation
            result['native_memory_streams']=probe_stream_arguments(workspace,config,discovery,result,clang,
                output/'stream-arguments',bindings=output,candidate_factory=stream_candidates,observer=stream_observation,category='stream_arguments')
        except Exception as error:
            failures.append(str(error))
            result.update(status='failed',failures=sorted(failures))
    if not failures and config.get('stream_standard_calls'):
        try:
            from functools import partial
            from .stream_calls import probe as probe_stream_calls, qualify as qualify_stream_calls
            from .stream_arguments import candidates as stream_candidates, observation as stream_observation, pending_observation, promote_files
            result['stream_call_contexts']=probe_stream_calls(workspace,config,result,discovery,output/'stream-callees')
            contexts=qualify_stream_calls(workspace,config,result)
            result['native_memory_streams']=probe_stream_arguments(workspace,config,discovery,result,clang,
                output/'stream-arguments-with-callees',bindings=output,reuse=output/'stream-arguments',
                candidate_factory=stream_candidates,observer=partial(stream_observation,contexts=contexts),category='stream_arguments',pending_observer=pending_observation)
            result['native_memory_streams']=promote_files(result,contexts,output/'stream-arguments-with-callees')
        except Exception as error:
            failures.append(str(error))
            result.update(status='failed',failures=sorted(failures))
    return failures


def build_index(workspace: Path, config: dict, discovery: dict, clang: str, output: Path, jobs: int = 1) -> dict:
    headers = [Header(**value) for value in discovery["headers"]]
    by_path = {str(Path(h.path).resolve()): h for h in headers}
    # Clang indexes installed includes, while discovery records frozen source
    # paths. Both paths must refer to the same known header identity.
    install_headers = workspace / config["install_root"] / "include" / "opencascade"
    for header in headers:
        installed = install_headers / header.include
        if not installed.is_file() or sha256(installed) != header.sha256:
            raise ValueError("Installed header is missing or differs from the frozen source: " + str(installed))
        by_path[str(installed.resolve())] = header
    flags = compiler_flags(workspace / config["compile_commands"], workspace / config["install_root"], config["rid"].startswith("win-"))
    toolkit_flags = {name: compiler_flags(workspace / config['compile_commands'], workspace / config['install_root'],
                                         config['rid'].startswith('win-'), name)
                     for name in sorted({header.toolkit for header in headers})}
    flags_by_header = {header.include: toolkit_flags[header.toolkit] for header in headers}
    replay = None
    if config.get("replay_ast_run"):
        from .ast_replay import AstReplay
        replay = AstReplay(workspace, config, discovery, by_path, output)
    fragments: list[dict] = []
    failures: list[str] = []
    batches = header_batches(headers)
    context = prerequisites(config, discovery)
    # JSON decoding and AST walking are CPU-bound Python work. Two separate
    # processes avoid the GIL while keeping full-tree memory bounded separately
    # from native build jobs. Do not set max_tasks_per_child: the frozen Python
    # runtime stalls after worker recycling with queued work (retained probe).
    with ProcessPoolExecutor(max_workers=max(1, min(2, jobs))) as executor:
        futures = {executor.submit(index_with_fallback, batch, by_path, clang, toolkit_flags[batch[0].toolkit], output, replay, context): batch for batch in batches}
        for future in as_completed(futures):
            try:
                fragments.extend(future.result())
            except Exception as error:
                failures.append(str(error))
    if not failures and config.get('concrete_template_types'):
        try:
            from .concrete_templates import probe as probe_concrete_templates
            fragments.extend(probe_concrete_templates(config, discovery, workspace / config['install_root'], clang, toolkit_flags, output))
        except Exception as error:
            failures.append(str(error))
    if not failures and config.get('auto_alias_template_instances'):
        try:
            from .alias_instances import probe as probe_alias_instances
            fragments.extend(probe_alias_instances(config, discovery, fragments, workspace / config['install_root'], clang, toolkit_flags, output))
        except Exception as error:
            failures.append(str(error))
    records, enums, aliases, scopes, conflicts = merge_fragments(fragments)
    from .alias_instances import prove_directive_bases, qualify_scoped_bases
    scoped_bases = qualify_scoped_bases(records, enums)
    if not failures and not conflicts:
        scoped_bases += prove_directive_bases(records, clang, flags_by_header, output)
    implementation_records = merge_implementation_records(fragments)
    write_json(output / "ast-conflicts.json", {"conflicts": conflicts})
    if conflicts:
        failures.append(f"{len(conflicts)} conflicting AST declarations; see ast-conflicts.json.")
    missing = sorted(set(config.get("required_index_types", [])) - records.keys())
    if not records:
        failures.append("No class declarations indexed from the installed OCCT headers.")
    if missing:
        failures.append("Required declarations missing from index: " + ", ".join(missing))
    traits = None
    inline_template_storage = []
    if not failures:
        try:
            traits = probe_traits(records, clang, flags, output, context, flags_by_header)
            probe_enum_storage(enums, clang, flags, output, context, flags_by_header)
            from .field_traits import probe_fields
            probe_fields(records, clang, flags, output, context, flags_by_header)
            from .linkage import verify_linkage
            library_owners = {name: owner for name, owner in discovery["toolkit_owners"].items()
                              if discovery.get("toolkit_kinds", {}).get(name, "library") == "library"}
            verify_linkage(workspace / config["install_root"], config["rid"], library_owners, records, scopes, output,
                           implementation_records=implementation_records)
            if config.get('production_toolchain') and config.get('require_inline_template_storage'):
                from .inline_template_storage import probe as probe_inline_template_storage
                inline_template_storage = probe_inline_template_storage(config,discovery,workspace / config['install_root'],clang,toolkit_flags,output)
        except Exception as error:
            failures.append(str(error))
    result = {"schema_version": 1, "status": "failed" if failures else "indexed_not_generated_or_compiled", "clang": clang, "flags": flags, "failures": sorted(failures), "records": [records[k] for k in sorted(records)], "enums": [enums[k] for k in sorted(enums)], "aliases": [aliases[k] for k in sorted(aliases)], "scopes": [scopes[k] for k in sorted(scopes)], "header_inputs": [{"include": h.include, "sha256": h.sha256} for h in headers]}
    result["type_traits"] = traits
    result['inline_template_storage'] = inline_template_storage
    result['implementation_records'] = [implementation_records[k] for k in sorted(implementation_records)]
    excluded = {json.dumps(item, sort_keys=True): item for fragment in fragments for item in fragment.get('excluded_declarations', [])}
    result['excluded_declarations'] = [excluded[key] for key in sorted(excluded)]
    result['toolkit_flags'] = toolkit_flags
    result['scoped_base_qualifications'] = scoped_bases
    post_index_probes(workspace, config, discovery, result, clang, output, failures)
    write_json(output / "index.json", result)
    if failures:
        raise RuntimeError(f"Clang indexing has {len(failures)} failures; no production SWIG inputs were published.")
    return result
