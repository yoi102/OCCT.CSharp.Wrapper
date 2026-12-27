#if ADDITIONAL_SCALAR_EVIDENCE
using System.Globalization;
using System.Numerics;
using System.Reflection;
using System.Runtime.CompilerServices;
using System.Runtime.ExceptionServices;
using OCCT;
using C = OCCT.ConcreteTemplateFixture;

// Expected integral promotion, narrowing, and unsigned modulo arithmetic is
// computed in BigInteger, independently of OCCT and without losing UInt64 bits.
static class ScalarCases
{
    static readonly string[] NewElements = ["bool", "unsignedchar", "unsignedlonglong"];
    static readonly Type[] Added = (from d in new[] { 2, 3, 4 } from e in NewElements select VectorType(d, e)).ToArray();
    static readonly Type[] All = (from d in new[] { 2, 3, 4 } from e in new[] { "int", "float", "double", "bool", "unsignedchar", "unsignedlonglong" }
                                  select VectorType(d, e)).Concat([VectorType(2, "short"), VectorType(2, "unsignedint")]).ToArray();
    static readonly Dictionary<string, MethodBase> Calls = new(StringComparer.Ordinal);
    static Type VectorType(int dimension, string element) => typeof(OCCTFoundation).Assembly.GetType($"OCCT.NCollection_Vec{dimension}_{element}_", true)!;
    static Type Element(Type t) => t.GetMethod("x", Type.EmptyTypes)!.ReturnType;
    static int Dim(Type t) => t.Name[15] - '0';
    static object Invoke(Type type, string name, object? receiver, params object[] arguments)
    {
        string key = type.FullName + "::" + name + "(" + string.Join(',', arguments.Select(x => x.GetType().FullName)) + ")";
        if (!Calls.TryGetValue(key, out MethodBase? member))
        {
            Type[] parameters = arguments.Select(x => x.GetType()).ToArray();
            member = name == ".ctor" ? type.GetConstructor(parameters) : type.GetMethod(name, parameters);
            if (member is null) throw new InvalidOperationException("Required scalar-domain API missing: " + key);
            Calls.Add(key, member);
        }
        try { return member is ConstructorInfo constructor ? constructor.Invoke(arguments) : ((MethodInfo)member).Invoke(receiver, arguments)!; }
        catch (TargetInvocationException error) when (error.InnerException is not null)
        { ExceptionDispatchInfo.Capture(error.InnerException).Throw(); throw; }
    }
    static object Call(object value, string name, params object[] args) => Invoke(value.GetType(), name, value, args);
    static object Static(Type type, string name, params object[] args) => Invoke(type, name, null, args);
    static IDisposable New(Type type, params object[] args) => (IDisposable)Static(type, ".ctor", args);
    static BigInteger Integer(object value) => value is bool b ? (b ? BigInteger.One : BigInteger.Zero) : new BigInteger(Convert.ToUInt64(value, CultureInfo.InvariantCulture));
    static object Narrow(Type element, BigInteger value)
    {
        if (element == typeof(bool)) return value != 0;
        int bits = element == typeof(byte) ? 8 : element == typeof(ushort) || element == typeof(short) ? 16 : element == typeof(uint) || element == typeof(int) ? 32 : 64;
        BigInteger modulus = BigInteger.One << bits;
        value = (value % modulus + modulus) % modulus;
        if ((element == typeof(int) || element == typeof(short)) && value >= modulus / 2) value -= modulus;
        if (element == typeof(byte)) return (byte)value;
        if (element == typeof(short)) return (short)value;
        if (element == typeof(int)) return (int)value;
        if (element == typeof(uint)) return (uint)value;
        if (element == typeof(ulong)) return (ulong)value;
        throw new InvalidOperationException("Unreviewed scalar expectation type.");
    }
    static object E(Type t, BigInteger value) => Narrow(Element(t), value);
    static object[] Components(Type t, params int[] values) => values.Select(x => E(t, x)).ToArray();
    static IDisposable Coordinates(Type t, object[] values) => New(t, values);
    static object[] Initial(Type t) => Components(t, Dim(t) switch { 2 => [6, 8], 3 => [2, 3, 6], _ => [1, 2, 2, 4] });
    static object[] Other(Type t) => Components(t, Dim(t) switch { 2 => [2, 4], 3 => [1, 1, 2], _ => [1, 1, 1, 2] });
    static void Equal(object actual, object expected, string name)
    { if (!actual.Equals(expected)) throw new InvalidOperationException($"{name}: {actual} ({actual.GetType()}) != {expected} ({expected.GetType()})"); }
    static void Vector(object value, object[] expected)
    { for (int n = 0; n < expected.Length; n++) Equal(Call(value, "xyzw"[n].ToString()), expected[n], value.GetType().Name + "." + n); }
    static void Result(object value, object[] expected) { using ((IDisposable)value) Vector(value, expected); }
    static object[] Zip(Type t, object[] a, object[] b, Func<BigInteger, BigInteger, BigInteger> operation) => a.Zip(b, (x, y) => E(t, operation(Integer(x), Integer(y)))).ToArray();
    static void Expect<T>(Action action) where T : Exception
    { try { action(); } catch (T) { return; } throw new InvalidOperationException("Expected " + typeof(T).Name); }
    static object Copy(Type t, object source)
    {
        string suffix = Element(t) == typeof(bool) ? "Bool" + Dim(t) : Element(t) == typeof(byte) ? "Byte" + Dim(t) : "UInt64_" + Dim(t);
        return Static(typeof(C), "Copy" + suffix, source);
    }

    public static void Run()
    {
        foreach (Type t in Added)
        {
            int dimension = Dim(t); object[] a0 = Initial(t), b0 = Other(t);
            Equal(Static(t, "Length"), dimension, "dimension");
            using var zero = New(t); Vector(zero, Enumerable.Repeat(E(t, 0), dimension).ToArray());
            using var uniform = New(t, E(t, 2)); Vector(uniform, Enumerable.Repeat(E(t, 2), dimension).ToArray());
            using var a = Coordinates(t, a0); using var b = Coordinates(t, b0); using var clone = New(t, a);
            using var across = (IDisposable)Copy(t, a); using var abs = (IDisposable)Call(a, "cwiseAbs");
            Equal(Call(a, "IsEqual", clone), true, "equality"); Equal(Call(a, "OperatorEqual", clone), true, "operator equality");
            // Bool test vectors can coincide after promotion; compare actual
            // components rather than assuming integer fixture inequality.
            Equal(Call(a, "OperatorNotEqual", b), !a0.SequenceEqual(b0), "operator inequality");
            Swizzles(t, a, a0); Constructors(t, a, a0);
            void Reset() => Call(a, "SetValues", a0);
            void Mutation(string name, object[] arguments, object[] expected)
            { using var result = (IDisposable)Call(a, name, arguments); Vector(a, expected); Reset(); Vector(result, expected); }
            foreach ((string op, Func<BigInteger, BigInteger, BigInteger> math) in new (string, Func<BigInteger, BigInteger, BigInteger>)[]
                     { ("Add", (x,y) => x+y), ("Subtract", (x,y) => x-y), ("Multiply", (x,y) => x*y), ("Divide", (x,y) => x/y) })
            {
                object[] expected = Zip(t, a0, b0, math);
                Mutation("Operator" + op + "Assign", [b], expected);
                Result(Static(typeof(OCCTFoundationFunctions), "Operator" + op, a, b), expected);
            }
            object scalar = E(t, 2);
            object[] multiplied = a0.Select(x => E(t, Integer(x) * Integer(scalar))).ToArray();
            object[] divided = a0.Select(x => E(t, Integer(x) / Integer(scalar))).ToArray();
            Mutation("OperatorMultiplyAssign", [scalar], multiplied); Mutation("OperatorDivideAssign", [scalar], divided);
            Call(a, "Multiply", scalar); Vector(a, multiplied); Reset();
            Result(Call(a, "Multiplied", scalar), multiplied); Result(Call(a, "OperatorMultiply", scalar), multiplied);
            Result(Call(a, "OperatorDivide", scalar), divided);
            Result(Call(a, "OperatorSubtract"), a0.Select(x => E(t, -Integer(x))).ToArray());
            Result(Call(a, "cwiseMin", b), Zip(t, a0, b0, BigInteger.Min));
            Result(Call(a, "cwiseMax", b), Zip(t, a0, b0, BigInteger.Max));
            Equal(Call(a, "minComp"), E(t, a0.Select(Integer).Min()), "minimum");
            Equal(Call(a, "maxComp"), E(t, a0.Select(Integer).Max()), "maximum");
            Equal(Call(a, "Dot", b), E(t, a0.Zip(b0, (x,y) => Integer(x)*Integer(y)).Aggregate(BigInteger.Zero, (x,y) => x+y)), "dot");
            if (dimension < 4)
            {
                object square = E(t, a0.Select(x => Integer(x)*Integer(x)).Aggregate(BigInteger.Zero, (x,y) => x+y));
                Equal(Call(a, "SquareModulus"), square, "square modulus");
                object modulus = E(t, new BigInteger(Math.Sqrt((double)Integer(square))));
                Equal(Call(a, "Modulus"), modulus, "modulus");
                for (int n = 0; n < dimension; n++) Result(Static(t, "D" + "XYZ"[n]), Enumerable.Range(0,dimension).Select(i => E(t,i==n?1:0)).ToArray());
                if (dimension == 3)
                {
                    object[] cross = new[] { (1,2,2,1), (2,0,0,2), (0,1,1,0) }
                        .Select(i => E(t, Integer(a0[i.Item1])*Integer(b0[i.Item2])-Integer(a0[i.Item3])*Integer(b0[i.Item4]))).ToArray();
                    Result(Static(t, "Cross", a, b), cross);
                    Result(Static(t, "GetLERP", a, b, E(t,0)), a0); Result(Static(t, "GetLERP", a, b, E(t,1)), b0);
                    object[] normalized = a0.Select(x => E(t, Integer(x)/Integer(modulus))).ToArray();
                    Result(Call(a,"Normalized"), normalized); Call(a,"Normalize"); Vector(a, normalized); Reset();
                }
            }
            Views(t, a, a0);
            if (string.IsNullOrWhiteSpace((string)Call(a,"DumpJson")) || string.IsNullOrWhiteSpace((string)Call(a,"DumpJson",0)))
                throw new InvalidOperationException("Missing original stream/default result.");
            using var read = (IDisposable)Call(a,"GetData"); using var reference = (IDisposable)Call(a,"xReference");
            a.Dispose(); a.Dispose(); Expect<ObjectDisposedException>(() => Call(a,"x"));
            Expect<ObjectDisposedException>(() => Copy(t,a)); Expect<ObjectDisposedException>(() => Call(a,"cwiseAbs"));
            Expect<ObjectDisposedException>(() => Static(typeof(OCCTFoundationFunctions),"OperatorAdd",a,b));
            Expect<InvalidOperationException>(() => Call(read,"Value",0UL)); Expect<InvalidOperationException>(() => Call(reference,"Length"));
            Vector(clone,a0); Vector(across,a0); Vector(abs,a0);
        }
        Conversions();
    }

    static void Constructors(Type t, object source, object[] values)
    {
        int d=Dim(t); string spelling=Element(t)==typeof(bool)?"bool":Element(t)==typeof(byte)?"unsignedchar":"unsignedlonglong";
        if(d>=3)
        {
            using var pair=Coordinates(VectorType(2,spelling),values[..2]);
            if(d==3)
            {
                Result(New(t,pair),[values[0],values[1],E(t,0)]); Result(New(t,pair,values[2]),values);
                Call(source,"SetValues",pair,values[2]);
            }
            else
            {
                Result(New(t,pair),[values[0],values[1],E(t,0),E(t,0)]);
                using var triple=Coordinates(VectorType(3,spelling),values[..3]);
                Result(New(t,triple),[values[0],values[1],values[2],E(t,0)]); Result(New(t,triple,values[3]),values);
                Call(source,"SetValues",triple,values[3]);
            }
            for(int n=0;n<d;n++) Equal(Call(source,"rgba"[n].ToString()),values[n],"color alias");
        }
        Vector(source,values);
    }
    static void Swizzles(Type t,object source,object[] values)
    {
        string axes="xyzw"[..values.Length]; var names=new HashSet<string>(StringComparer.Ordinal);
        foreach(char a in axes) foreach(char b in axes) if(a!=b)
        { names.Add($"{a}{b}"); if(values.Length>2) foreach(char c in axes) if(c!=a&&c!=b) names.Add($"{a}{b}{c}"); }
        if(values.Length==4) foreach(char a in "rgb") foreach(char b in "rgb") foreach(char c in "rgb")
            if(a!=b&&a!=c&&b!=c) names.Add($"{a}{b}{c}");
        foreach(string name in names) Result(Call(source,name),name.Select(c=>values[c switch{'r'=>0,'g'=>1,'b'=>2,_=>axes.IndexOf(c)}]).ToArray());
        if(names.Count!=(values.Length==2?2:values.Length==3?12:42)) throw new InvalidOperationException("Incomplete scalar swizzle requirement.");
    }
    static void Views(Type t,object owner,object[] initial)
    {
        using var read=(IDisposable)Call(owner,"GetData"); using var mutable=(IDisposable)Call(owner,"ChangeData");
        using var cr=(IDisposable)Call(owner,"AsReadOnlyBuffer"); using var cw=(IDisposable)Call(owner,"AsMutableBuffer");
        Equal(Call(read,"Length"),(ulong)initial.Length,"view extent"); Equal(Call(read,"IsReadOnly"),true,"read-only");
        Equal(Call(mutable,"IsReadOnly"),false,"mutable"); Equal(Call(cr,"IsReadOnly"),true,"conversion read-only"); Equal(Call(cw,"IsReadOnly"),false,"conversion mutable");
        object high=Element(t)==typeof(bool)?true:Element(t)==typeof(byte)?(object)byte.MaxValue:ulong.MaxValue;
        for(ulong n=0;n<(ulong)initial.Length;n++)
        { Equal(Call(read,"Value",n),initial[n],"initial view"); Call(mutable,"SetValue",n,high); Equal(Call(cr,"Value",n),high,"exact high-bit view"); Call(cw,"SetValue",n,initial[n]); }
        Expect<ArgumentException>(()=>Call(read,"SetValue",0UL,E(t,0))); Expect<ArgumentOutOfRangeException>(()=>Call(mutable,"Value",ulong.MaxValue));
        using var share=(IDisposable)Call(mutable,"Share"); mutable.Dispose(); Equal(Call(share,"Value",0UL),initial[0],"shared view");
        var aliases=new List<(string,int)>{("x",0),("y",1)};
        if(initial.Length>=3) aliases.AddRange([("z",2),("r",0),("g",1),("b",2)]);
        if(initial.Length==4) aliases.AddRange([("w",3),("a",3)]);
        foreach(var (name,axis) in aliases)
        {
            using var reference=(IDisposable)Call(owner,name+"Reference"); Equal(Call(reference,"Length"),1UL,"reference extent");
            Equal(Call(reference,"IsReadOnly"),false,"mutable reference"); Equal(Call(reference,"Value",0UL),initial[axis],"reference value");
            Call(reference,"SetValue",0UL,high); Equal(Call(owner,"xyzw"[axis].ToString()),high,"reference high bits"); Call(owner,"SetValues",initial);
        }
        share.Dispose(); Expect<ObjectDisposedException>(()=>Call(share,"Value",0UL)); Vector(owner,initial);
    }
    static object ConvertExpected(Type target,object value)
    {
        if(target==typeof(bool)) return value is bool b?b:Convert.ToDouble(value,CultureInfo.InvariantCulture)!=0;
        if(target==typeof(float)) return Convert.ToSingle(value,CultureInfo.InvariantCulture);
        if(target==typeof(double)) return Convert.ToDouble(value,CultureInfo.InvariantCulture);
        BigInteger number=value is bool flag?(flag?BigInteger.One:BigInteger.Zero):value is float or double?
            new BigInteger(Math.Truncate(Convert.ToDouble(value,CultureInfo.InvariantCulture))):value is int or short?
            new BigInteger(Convert.ToInt64(value,CultureInfo.InvariantCulture)):Integer(value);
        return Narrow(target,number);
    }
    static void Conversions()
    {
        foreach(Type sourceType in All) foreach(Type target in All)
            if(sourceType!=target&&Dim(sourceType)==Dim(target)&&(Added.Contains(sourceType)||Added.Contains(target)))
        {
            int d=Dim(sourceType); Type se=Element(sourceType);
            object[] components=Enumerable.Range(0,d).Select(n=>se==typeof(bool)?(object)(n%2==0):se==typeof(float)?(float)(2.75+n):
                se==typeof(double)?(double)(2.75+n):Narrow(se,2+n)).ToArray();
            using var source=Coordinates(sourceType,components); using var result=New(target,source); source.Dispose();
            Vector(result,components.Select(x=>ConvertExpected(Element(target),x)).ToArray());
            Expect<ObjectDisposedException>(()=>{using var bad=New(target,source);});
        }
    }

    public static void Edges()
    {
        foreach(Type t in Added)
        {
            Type element=Element(t); int d=Dim(t);
            object max=element==typeof(bool)?true:element==typeof(byte)?(object)byte.MaxValue:ulong.MaxValue;
            object[] values=Enumerable.Range(0,d).Select(n=>n%2==0?max:E(t,0)).ToArray();
            using var source=Coordinates(t,values); using var copy=(IDisposable)Call(source,"cwiseAbs");
            foreach(Type target in All.Where(x=>Dim(x)==d&&x!=t))
            { using var converted=New(target,source); Vector(converted,values.Select(x=>ConvertExpected(Element(target),x)).ToArray()); }
            source.Dispose(); Vector(copy,values);
            Type doubles=VectorType(d,"double");
            double boundary=element==typeof(ulong)?18446744073709551616d:256d;
            foreach(double candidate in new[]{double.NaN,double.PositiveInfinity,double.NegativeInfinity,-1d,boundary})
            {
                object[] components=Enumerable.Repeat<object>(0d,d).ToArray();components[^1]=candidate;
                using var input=Coordinates(doubles,components);
                if(element==typeof(bool)) { using var legal=New(t,input); Vector(legal,components.Select(x=>ConvertExpected(element,x)).ToArray()); }
                else Expect<ArgumentException>(()=>{using var invalid=New(t,input);});
                components[^1]=-0.75; Call(input,"SetValues",components); using var recovered=New(t,input);
                Vector(recovered,components.Select(x=>ConvertExpected(element,x)).ToArray());
            }
            if(element!=typeof(bool))
            {
                object[] components=Enumerable.Repeat<object>(Math.BitDecrement(boundary),d).ToArray();
                using var input=Coordinates(doubles,components); using var maximum=New(t,input);
                Vector(maximum,components.Select(x=>ConvertExpected(element,x)).ToArray());
            }
            var retained=Retain(t);
            for(int n=0;n<2;n++){GC.Collect();GC.WaitForPendingFinalizers();GC.Collect();}
            if(!retained.Owner.IsAlive) throw new InvalidOperationException("Scalar Share lost its CLR root.");
            Equal(Call(retained.View,"Value",0UL),Initial(t)[0],"retained root"); ((IDisposable)retained.View).Dispose();
            for(int n=0;n<8&&retained.Owner.IsAlive;n++){GC.Collect();GC.WaitForPendingFinalizers();GC.Collect();}
            if(retained.Owner.IsAlive) throw new InvalidOperationException("Disposed scalar Share retained its root.");
        }
        var abandoned=Abandon();
        for(int n=0;n<8&&abandoned.Any(x=>x.IsAlive);n++){GC.Collect();GC.WaitForPendingFinalizers();GC.Collect();}
        if(abandoned.Any(x=>x.IsAlive)) throw new InvalidOperationException("Additional scalar finalizer did not run.");
        Check.Zero();
    }
    [MethodImpl(MethodImplOptions.NoInlining)]
    static (object View,WeakReference Owner) Retain(Type t)
    { var owner=Coordinates(t,Initial(t));using var first=(IDisposable)Call(owner,"ChangeData");return(Call(first,"Share"),new WeakReference(owner)); }
    [MethodImpl(MethodImplOptions.NoInlining)]
    static WeakReference[] Abandon()=>Added.SelectMany(t=>Enumerable.Range(0,8).Select(_=>new WeakReference(Coordinates(t,Initial(t))))).ToArray();

    public static IEnumerable<object> Faults()
    {
        foreach(Type type in Added) foreach(string mode in new[]{"value","copy","abs","view","reference","share","cross","from-double","to-double","mutable-return","adl-return","dump"})
        {
            int points=Fault(type,mode,int.MaxValue);Check.Zero();
            for(int point=1;point<=points;point++)for(int repeat=0;repeat<10;repeat++){_=Fault(type,mode,point);Check.Zero();}
            _=Fault(type,mode,int.MaxValue);Check.Zero();
            Console.WriteLine($"scalar-allocation-mode={type.Name}/{mode}, points={points}");
            yield return new{mode=type.Name+"/"+mode,points,failures=points*10,status="passed"};
        }
    }
    static int Fault(Type t,string mode,int point)
    {
        using var a=Coordinates(t,Initial(t));using var b=Coordinates(t,Other(t));
        Type doubles=VectorType(Dim(t),"double");using var input=Coordinates(doubles,Enumerable.Repeat<object>(2d,Dim(t)).ToArray());
        IDisposable? result=null;bool failed=false;C.ArmAllocation(point);
        try
        {
            result=mode switch{"value"=>Coordinates(t,Initial(t)),"copy"=>New(t,a),"abs"=>(IDisposable)Call(a,"cwiseAbs"),
                "view"=>(IDisposable)Call(a,"ChangeData"),"reference"=>(IDisposable)Call(a,"xReference"),"share"=>Shared(a),
                "cross"=>(IDisposable)Copy(t,a),"from-double"=>New(t,input),"to-double"=>New(doubles,a),
                "mutable-return"=>(IDisposable)Call(a,"OperatorAddAssign",b),"adl-return"=>(IDisposable)Static(typeof(OCCTFoundationFunctions),"OperatorAdd",a,b),
                "dump"=>Dump(a),_=>throw new InvalidOperationException("Unknown scalar fault mode.")};
        }
        catch(OutOfMemoryException){failed=true;}
        int observed=C.AllocationCalls();C.ArmAllocation(0);result?.Dispose();Call(a,"SetValues",Initial(t));Vector(a,Initial(t));
        if(point==int.MaxValue?failed||observed==0:!failed||observed!=point)
            throw new InvalidOperationException($"Scalar allocation fault not translated: {t.Name}/{mode}/{point}/{observed}/{failed}");
        return observed;
    }
    static IDisposable Shared(object owner){using var view=(IDisposable)Call(owner,"ChangeData");return(IDisposable)Call(view,"Share");}
    static IDisposable? Dump(object owner){_=Call(owner,"DumpJson");return null;}
}
#endif
