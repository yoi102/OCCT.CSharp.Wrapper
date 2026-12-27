"""Read actual call targets with the frozen compiler's libclang C API.

This performs semantic parsing only. No objects, wrapper syntax compilation or
runtime tests occur. Cursors are serialized before their translation unit dies.
"""
from pathlib import Path
import ctypes as C
from .model import sha256


class String(C.Structure):_fields_=[('data',C.c_void_p),('flags',C.c_uint)]
class Cursor(C.Structure):_fields_=[('kind',C.c_int),('xdata',C.c_int),('data',C.c_void_p*3)]
class Location(C.Structure):_fields_=[('data',C.c_void_p*2),('integer',C.c_uint)]
class Range(C.Structure):_fields_=[('data',C.c_void_p*2),('begin',C.c_uint),('end',C.c_uint)]
class Type(C.Structure):_fields_=[('kind',C.c_int),('data',C.c_void_p*2)]
Visitor=C.CFUNCTYPE(C.c_uint,Cursor,Cursor,C.c_void_p)
InclusionVisitor=C.CFUNCTYPE(None,C.c_void_p,C.POINTER(Location),C.c_uint,C.c_void_p)


class Reader:
    def __init__(self,library):
        self.library_path=library;self.library=C.CDLL(str(library));self.functions={}
        signatures={
            'getCString':(C.c_char_p,[String]),'disposeString':(None,[String]),'getClangVersion':(String,[]),
            'createIndex':(C.c_void_p,[C.c_int,C.c_int]),'disposeIndex':(None,[C.c_void_p]),
            'parseTranslationUnit2':(C.c_int,[C.c_void_p,C.c_char_p,C.POINTER(C.c_char_p),C.c_int,C.c_void_p,C.c_uint,C.c_uint,C.POINTER(C.c_void_p)]),
            'disposeTranslationUnit':(None,[C.c_void_p]),'getTranslationUnitCursor':(Cursor,[C.c_void_p]),
            'getCursorKindSpelling':(String,[C.c_int]),'getCursorSpelling':(String,[Cursor]),
            'getCursorReferenced':(Cursor,[Cursor]),'getCursorSemanticParent':(Cursor,[Cursor]),
            'getCursorLocation':(Location,[Cursor]),'getCursorExtent':(Range,[Cursor]),
            'getRangeStart':(Location,[Range]),'getRangeEnd':(Location,[Range]),
            'getExpansionLocation':(None,[Location,C.POINTER(C.c_void_p),C.POINTER(C.c_uint),C.POINTER(C.c_uint),C.POINTER(C.c_uint)]),
            'getFileName':(String,[C.c_void_p]),'Cursor_getMangling':(String,[Cursor]),'getCursorUSR':(String,[Cursor]),
            'getCursorType':(Type,[Cursor]),'getCanonicalType':(Type,[Type]),'getTypeSpelling':(String,[Type]),
            'getNumArgTypes':(C.c_int,[Type]),'getArgType':(Type,[Type,C.c_uint]),'getResultType':(Type,[Type]),
            'getNumDiagnostics':(C.c_uint,[C.c_void_p]),'getDiagnostic':(C.c_void_p,[C.c_void_p,C.c_uint]),
            'formatDiagnostic':(String,[C.c_void_p,C.c_uint]),'getDiagnosticSeverity':(C.c_int,[C.c_void_p]),
            'disposeDiagnostic':(None,[C.c_void_p]),'visitChildren':(C.c_uint,[Cursor,Visitor,C.c_void_p]),
            'getInclusions':(None,[C.c_void_p,InclusionVisitor,C.c_void_p]),
        }
        for name,(result,args) in signatures.items():
            function=getattr(self.library,'clang_'+name);function.restype=result;function.argtypes=args
            self.functions[name]=function

    def string(self,value):
        try:return (self.functions['getCString'](value) or b'').decode('utf-8')
        finally:self.functions['disposeString'](value)

    def text(self,name,*args):return self.string(self.functions[name](*args))
    def typename(self,t):return self.text('getTypeSpelling',t)
    def canonical(self,t):return self.typename(self.functions['getCanonicalType'](t))
    def version(self):return self.text('getClangVersion')

    def parse(self,source,flags,targets):
        f=self.functions;index=f['createIndex'](0,0);unit=C.c_void_p();calls=[];files=set();errors=[]
        targets={Path(p).resolve() for p in targets};path_cache={};declarations={};hashes={}
        def digest(path):
            if path not in hashes:hashes[path]=sha256(path)
            return hashes[path]
        def file_path(file):
            key=file.value if isinstance(file,C.c_void_p) else file
            if key not in path_cache:path_cache[key]=Path(self.text('getFileName',file)).resolve() if key else None
            return path_cache[key]
        def position(location):
            file=C.c_void_p();offset=C.c_uint()
            f['getExpansionLocation'](location,C.byref(file),None,None,C.byref(offset))
            return file_path(file),offset.value
        def context(cursor):
            result=[]
            for _ in range(32):
                cursor=f['getCursorSemanticParent'](cursor)
                if not cursor.kind:break
                kind=self.text('getCursorKindSpelling',cursor.kind)
                if kind=='TranslationUnit':break
                result.append({'kind':kind,'name':self.text('getCursorSpelling',cursor)})
            return list(reversed(result))
        def declaration(cursor):
            usr=self.text('getCursorUSR',cursor)
            if usr in declarations:return declarations[usr]
            t=f['getCursorType'](cursor);num=f['getNumArgTypes'](t);path,offset=position(f['getCursorLocation'](cursor))
            result={'name':self.text('getCursorSpelling',cursor),'kind':self.text('getCursorKindSpelling',cursor.kind),
                'usr':usr,'symbol':self.text('Cursor_getMangling',cursor),'type':self.typename(t),
                'canonical_type':self.canonical(t),'result':self.canonical(f['getResultType'](t)),
                'parameters':[self.canonical(f['getArgType'](t,i)) for i in range(max(0,num))],
                'parents':context(cursor),'source':None if not path else {'path':str(path),'offset':offset,'sha256':digest(path)}}
            declarations[usr]=result
            return result
        @Visitor
        def visit(cursor,parent,data):
            try:
                path,offset=position(f['getCursorLocation'](cursor))
                if path and path not in targets:return 1
                kind=self.text('getCursorKindSpelling',cursor.kind)
                if kind=='CallExpr' and path in targets:
                    extent=f['getCursorExtent'](cursor);begin=position(f['getRangeStart'](extent));end=position(f['getRangeEnd'](extent))
                    if begin[0]==end[0]==path:
                        target=f['getCursorReferenced'](cursor)
                        calls.append({'path':str(path),'begin':begin[1],'end':end[1],'callee':declaration(target)})
                return 2
            except BaseException as error:
                errors.append(type(error).__name__+': '+str(error));return 0
        @InclusionVisitor
        def include(file,locations,length,data):
            try:
                path=file_path(file)
                if path:files.add(path)
            except BaseException as error:errors.append(str(error))
        try:
            from .canonical_types import resource_arguments
            parse_flags=[*resource_arguments(self.library_path),*flags]
            arguments=(C.c_char_p*len(parse_flags))(*(a.encode('utf-8') for a in parse_flags))
            exit_code=f['parseTranslationUnit2'](index,str(source).encode('utf-8'),arguments,len(parse_flags),None,0,0,C.byref(unit))
            if exit_code or not unit.value:raise ValueError('libclang semantic parse failed: '+str(exit_code))
            diagnostics=[]
            for i in range(f['getNumDiagnostics'](unit)):
                diagnostic=f['getDiagnostic'](unit,i)
                try:diagnostics.append({'severity':f['getDiagnosticSeverity'](diagnostic),'message':self.text('formatDiagnostic',diagnostic,0)})
                finally:f['disposeDiagnostic'](diagnostic)
            f['getInclusions'](unit,include,None)
            f['visitChildren'](f['getTranslationUnitCursor'](unit),visit,None)
            if errors:raise ValueError('Semantic cursor extraction failed: '+str(errors))
            return {'status':'parsed_semantic_call_targets_only','version':self.version(),'source':{'path':str(source),'sha256':sha256(source)},
                'flags':flags,'exit_code':exit_code,'diagnostics':diagnostics,'targets':sorted(str(p) for p in targets),
                'included_files':[{'path':str(p),'sha256':sha256(p)} for p in sorted(files)],'calls':calls}
        finally:
            if unit.value:f['disposeTranslationUnit'](unit)
            f['disposeIndex'](index)
