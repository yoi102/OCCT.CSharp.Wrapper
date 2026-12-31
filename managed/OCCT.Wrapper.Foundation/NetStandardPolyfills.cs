#if NETSTANDARD2_0
using System;
using System.Collections.Generic;
using System.Globalization;
using System.Text;

namespace System.Diagnostics.CodeAnalysis
{
    [AttributeUsage(AttributeTargets.Field | AttributeTargets.Parameter | AttributeTargets.Property | AttributeTargets.ReturnValue, Inherited = false)]
    internal sealed class MaybeNullAttribute : Attribute
    {
    }
}

namespace OCCT
{
    internal enum MinimalJsonValueKind
    {
        Undefined,
        Object,
        Array,
        String,
        Number,
        True,
        False,
        Null,
    }

    internal readonly struct MinimalJsonProperty
    {
        internal string Name { get; }
        internal MinimalJsonElement Value { get; }

        internal MinimalJsonProperty(string name, MinimalJsonElement value)
        {
            Name = name;
            Value = value;
        }
    }

    internal readonly struct MinimalJsonElement
    {
        private readonly object? value;
        internal MinimalJsonValueKind ValueKind { get; }

        internal MinimalJsonElement(MinimalJsonValueKind kind, object? value)
        {
            ValueKind = kind;
            this.value = value;
        }

        internal MinimalJsonElement GetProperty(string propertyName)
        {
            if (TryGetProperty(propertyName, out MinimalJsonElement found))
                return found;
            throw new KeyNotFoundException("Missing JSON property: " + propertyName);
        }

        internal bool TryGetProperty(string propertyName, out MinimalJsonElement found)
        {
            if (ValueKind != MinimalJsonValueKind.Object)
                throw new InvalidOperationException("JSON value is not an object.");
            var properties = (List<MinimalJsonProperty>)value!;
            // Match System.Text.Json: last property wins for direct lookups, while EnumerateObject yields all entries.
            for (int i = properties.Count - 1; i >= 0; --i)
            {
                if (string.Equals(properties[i].Name, propertyName, StringComparison.Ordinal))
                {
                    found = properties[i].Value;
                    return true;
                }
            }
            found = default;
            return false;
        }

        internal string? GetString() => ValueKind switch
        {
            MinimalJsonValueKind.String => (string?)value,
            MinimalJsonValueKind.Null => null,
            _ => throw new InvalidOperationException("JSON value is not a string."),
        };

        internal int GetInt32()
        {
            if (ValueKind != MinimalJsonValueKind.Number)
                throw new InvalidOperationException("JSON value is not a number.");
            return int.Parse((string)value!, NumberStyles.Integer, CultureInfo.InvariantCulture);
        }

        internal IEnumerable<MinimalJsonElement> EnumerateArray()
        {
            if (ValueKind != MinimalJsonValueKind.Array)
                throw new InvalidOperationException("JSON value is not an array.");
            return (List<MinimalJsonElement>)value!;
        }

        internal IEnumerable<MinimalJsonProperty> EnumerateObject()
        {
            if (ValueKind != MinimalJsonValueKind.Object)
                throw new InvalidOperationException("JSON value is not an object.");
            return (List<MinimalJsonProperty>)value!;
        }
    }

    internal sealed class MinimalJsonDocument : IDisposable
    {
        internal MinimalJsonElement RootElement { get; }

        private MinimalJsonDocument(MinimalJsonElement root) => RootElement = root;

        public void Dispose() { }

        internal static MinimalJsonDocument Parse(string json)
        {
            if (json is null) throw new ArgumentNullException(nameof(json));
            var parser = new Parser(json);
            MinimalJsonElement root = parser.ParseRoot();
            return new MinimalJsonDocument(root);
        }

        private ref struct Parser
        {
            private readonly string text;
            private int index;

            internal Parser(string text)
            {
                this.text = text;
                index = text.Length > 0 && text[0] == '\uFEFF' ? 1 : 0;
            }

            internal MinimalJsonElement ParseRoot()
            {
                SkipWhitespace();
                MinimalJsonElement root = ParseValue(0);
                SkipWhitespace();
                if (index != text.Length)
                    throw new FormatException("Unexpected trailing characters in JSON document.");
                return root;
            }

            private MinimalJsonElement ParseValue(int depth)
            {
                if (depth > 64)
                    throw new FormatException("JSON nesting exceeds the supported limit.");
                SkipWhitespace();
                if (index >= text.Length)
                    throw new FormatException("Unexpected end of JSON document.");
                char ch = text[index];
                if (ch == '{') return ParseObject(depth + 1);
                if (ch == '[') return ParseArray(depth + 1);
                if (ch == '"') return new MinimalJsonElement(MinimalJsonValueKind.String, ParseString());
                if (ch == 't') { ExpectLiteral("true"); return new MinimalJsonElement(MinimalJsonValueKind.True, true); }
                if (ch == 'f') { ExpectLiteral("false"); return new MinimalJsonElement(MinimalJsonValueKind.False, false); }
                if (ch == 'n') { ExpectLiteral("null"); return new MinimalJsonElement(MinimalJsonValueKind.Null, null); }
                if (ch == '-' || (ch >= '0' && ch <= '9')) return new MinimalJsonElement(MinimalJsonValueKind.Number, ParseNumber());
                throw new FormatException("Unexpected token in JSON document at offset " + index + ".");
            }

            private MinimalJsonElement ParseObject(int depth)
            {
                index++; // '{'
                var properties = new List<MinimalJsonProperty>();
                SkipWhitespace();
                if (index < text.Length && text[index] == '}')
                {
                    index++;
                    return new MinimalJsonElement(MinimalJsonValueKind.Object, properties);
                }
                while (true)
                {
                    SkipWhitespace();
                    if (index >= text.Length || text[index] != '"')
                        throw new FormatException("Expected JSON property name string.");
                    string name = ParseString();
                    SkipWhitespace();
                    if (index >= text.Length || text[index] != ':')
                        throw new FormatException("Expected ':' after JSON property name.");
                    index++;
                    MinimalJsonElement val = ParseValue(depth);
                    properties.Add(new MinimalJsonProperty(name, val));
                    SkipWhitespace();
                    if (index >= text.Length)
                        throw new FormatException("Unterminated JSON object.");
                    if (text[index] == '}')
                    {
                        index++;
                        return new MinimalJsonElement(MinimalJsonValueKind.Object, properties);
                    }
                    if (text[index] != ',')
                        throw new FormatException("Expected ',' or '}' in JSON object.");
                    index++;
                }
            }

            private MinimalJsonElement ParseArray(int depth)
            {
                index++; // '['
                var items = new List<MinimalJsonElement>();
                SkipWhitespace();
                if (index < text.Length && text[index] == ']')
                {
                    index++;
                    return new MinimalJsonElement(MinimalJsonValueKind.Array, items);
                }
                while (true)
                {
                    items.Add(ParseValue(depth));
                    SkipWhitespace();
                    if (index >= text.Length)
                        throw new FormatException("Unterminated JSON array.");
                    if (text[index] == ']')
                    {
                        index++;
                        return new MinimalJsonElement(MinimalJsonValueKind.Array, items);
                    }
                    if (text[index] != ',')
                        throw new FormatException("Expected ',' or ']' in JSON array.");
                    index++;
                }
            }

            private string ParseString()
            {
                index++; // '"'
                var builder = new StringBuilder();
                while (index < text.Length)
                {
                    char ch = text[index++];
                    if (ch == '"')
                        return builder.ToString();
                    if (ch < 0x20)
                        throw new FormatException("Unescaped control character in JSON string.");
                    if (ch != '\\')
                    {
                        builder.Append(ch);
                        continue;
                    }
                    if (index >= text.Length)
                        throw new FormatException("Unterminated escape sequence in JSON string.");
                    char escaped = text[index++];
                    switch (escaped)
                    {
                        case '"': builder.Append('"'); break;
                        case '\\': builder.Append('\\'); break;
                        case '/': builder.Append('/'); break;
                        case 'b': builder.Append('\b'); break;
                        case 'f': builder.Append('\f'); break;
                        case 'n': builder.Append('\n'); break;
                        case 'r': builder.Append('\r'); break;
                        case 't': builder.Append('\t'); break;
                        case 'u':
                            if (index + 4 > text.Length)
                                throw new FormatException("Truncated Unicode escape in JSON string.");
                            int code = int.Parse(text.Substring(index, 4), NumberStyles.HexNumber, CultureInfo.InvariantCulture);
                            index += 4;
                            builder.Append((char)code);
                            break;
                        default:
                            throw new FormatException("Invalid escape sequence in JSON string: \\" + escaped);
                    }
                }
                throw new FormatException("Unterminated JSON string.");
            }

            private string ParseNumber()
            {
                int start = index;
                if (text[index] == '-') index++;
                if (index >= text.Length || text[index] < '0' || text[index] > '9')
                    throw new FormatException("Invalid JSON number.");
                if (text[index] == '0')
                {
                    index++;
                }
                else
                {
                    while (index < text.Length && text[index] >= '0' && text[index] <= '9') index++;
                }
                if (index < text.Length && text[index] == '.')
                {
                    index++;
                    if (index >= text.Length || text[index] < '0' || text[index] > '9')
                        throw new FormatException("Invalid JSON fraction.");
                    while (index < text.Length && text[index] >= '0' && text[index] <= '9') index++;
                }
                if (index < text.Length && (text[index] == 'e' || text[index] == 'E'))
                {
                    index++;
                    if (index < text.Length && (text[index] == '+' || text[index] == '-')) index++;
                    if (index >= text.Length || text[index] < '0' || text[index] > '9')
                        throw new FormatException("Invalid JSON exponent.");
                    while (index < text.Length && text[index] >= '0' && text[index] <= '9') index++;
                }
                return text.Substring(start, index - start);
            }

            private void ExpectLiteral(string literal)
            {
                if (index + literal.Length > text.Length || string.CompareOrdinal(text, index, literal, 0, literal.Length) != 0)
                    throw new FormatException("Expected JSON literal: " + literal);
                index += literal.Length;
            }

            private void SkipWhitespace()
            {
                while (index < text.Length)
                {
                    char ch = text[index];
                    if (ch == ' ' || ch == '\t' || ch == '\r' || ch == '\n') index++;
                    else break;
                }
            }
        }
    }
}
#endif
