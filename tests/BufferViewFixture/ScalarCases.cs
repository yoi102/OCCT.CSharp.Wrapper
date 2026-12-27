using System.Runtime.CompilerServices;
using OCCT;

internal static class ScalarCases
{
    static bool Argument(Action action) { try{action();return false;}catch(ArgumentException){return true;} }
    static bool Bounds(Action action) { try{action();return false;}catch(ArgumentOutOfRangeException){return true;} }
    static bool Disposed(Action action) { try{action();return false;}catch(InvalidOperationException){return true;} }
    public static void Check()
    {
        {
            using var owner=new Int16Owner();using var copy=new Int16Owner(owner);
            using var read=owner.Read();using var write=owner.Write();using var copyRead=copy.Read();
            if(read.Length()!=2 || !read.IsReadOnly() || write.IsReadOnly() || read.Value(0)!=short.MinValue || read.Value(1)!=short.MaxValue)
                throw new InvalidOperationException("Int16Owner element width/value changed.");
            if(!Argument(()=>read.SetValue(0,(short)-7)) || !Bounds(()=>write.SetValue(2,(short)-7)) || !Bounds(()=>read.Value(ulong.MaxValue)))
                throw new InvalidOperationException("Int16Owner readonly/bounds check failed.");
            write.SetValue(0,(short)-7);
            if(read.Value(0)!=(short)-7 || copyRead.Value(0)!=short.MinValue)throw new InvalidOperationException("Int16Owner native mutation/copy failed.");
            using var shared=write.Share();write.Dispose();
            if(shared.Value(0)!=(short)-7 || !Disposed(()=>write.Value(0)))throw new InvalidOperationException("Int16Owner Share or view disposal failed.");
            owner.Dispose();owner.Dispose();
            if(!Disposed(()=>read.Value(0)) || !Disposed(()=>shared.Value(0)) || !Disposed(()=>owner.Read()) || copyRead.Value(1)!=short.MaxValue)
                throw new InvalidOperationException("Int16Owner owner disposal invalidation failed.");
        }
        {
            using var owner=new UInt32Owner();using var copy=new UInt32Owner(owner);
            using var read=owner.Read();using var write=owner.Write();using var copyRead=copy.Read();
            if(read.Length()!=2 || !read.IsReadOnly() || write.IsReadOnly() || read.Value(0)!=0x80000007U || read.Value(1)!=uint.MaxValue)
                throw new InvalidOperationException("UInt32Owner element width/value changed.");
            if(!Argument(()=>read.SetValue(0,0xdeadbeefU)) || !Bounds(()=>write.SetValue(2,0xdeadbeefU)) || !Bounds(()=>read.Value(ulong.MaxValue)))
                throw new InvalidOperationException("UInt32Owner readonly/bounds check failed.");
            write.SetValue(0,0xdeadbeefU);
            if(read.Value(0)!=0xdeadbeefU || copyRead.Value(0)!=0x80000007U)throw new InvalidOperationException("UInt32Owner native mutation/copy failed.");
            using var shared=write.Share();write.Dispose();
            if(shared.Value(0)!=0xdeadbeefU || !Disposed(()=>write.Value(0)))throw new InvalidOperationException("UInt32Owner Share or view disposal failed.");
            owner.Dispose();owner.Dispose();
            if(!Disposed(()=>read.Value(0)) || !Disposed(()=>shared.Value(0)) || !Disposed(()=>owner.Read()) || copyRead.Value(1)!=uint.MaxValue)
                throw new InvalidOperationException("UInt32Owner owner disposal invalidation failed.");
        }
        {
            using var owner=new UInt8Owner();using var copy=new UInt8Owner(owner);
            using var read=owner.Read();using var write=owner.Write();using var copyRead=copy.Read();
            if(read.Length()!=2 || !read.IsReadOnly() || write.IsReadOnly() || read.Value(0)!=(byte)128 || read.Value(1)!=byte.MaxValue)
                throw new InvalidOperationException("UInt8Owner element width/value changed.");
            if(!Argument(()=>read.SetValue(0,(byte)7)) || !Bounds(()=>write.SetValue(2,(byte)7)) || !Bounds(()=>read.Value(ulong.MaxValue)))
                throw new InvalidOperationException("UInt8Owner readonly/bounds check failed.");
            write.SetValue(0,(byte)7);
            if(read.Value(0)!=(byte)7 || copyRead.Value(0)!=(byte)128)throw new InvalidOperationException("UInt8Owner native mutation/copy failed.");
            using var shared=write.Share();write.Dispose();
            if(shared.Value(0)!=(byte)7 || !Disposed(()=>write.Value(0)))throw new InvalidOperationException("UInt8Owner Share or view disposal failed.");
            owner.Dispose();owner.Dispose();
            if(!Disposed(()=>read.Value(0)) || !Disposed(()=>shared.Value(0)) || !Disposed(()=>owner.Read()) || copyRead.Value(1)!=byte.MaxValue)
                throw new InvalidOperationException("UInt8Owner owner disposal invalidation failed.");
        }
        {
            using var owner=new BooleanOwner();using var copy=new BooleanOwner(owner);
            using var read=owner.Read();using var write=owner.Write();using var copyRead=copy.Read();
            if(read.Length()!=2 || !read.IsReadOnly() || write.IsReadOnly() || read.Value(0)!=true || read.Value(1)!=false)
                throw new InvalidOperationException("BooleanOwner element width/value changed.");
            if(!Argument(()=>read.SetValue(0,false)) || !Bounds(()=>write.SetValue(2,false)) || !Bounds(()=>read.Value(ulong.MaxValue)))
                throw new InvalidOperationException("BooleanOwner readonly/bounds check failed.");
            write.SetValue(0,false);
            if(read.Value(0)!=false || copyRead.Value(0)!=true)throw new InvalidOperationException("BooleanOwner native mutation/copy failed.");
            using var shared=write.Share();write.Dispose();
            if(shared.Value(0)!=false || !Disposed(()=>write.Value(0)))throw new InvalidOperationException("BooleanOwner Share or view disposal failed.");
            owner.Dispose();owner.Dispose();
            if(!Disposed(()=>read.Value(0)) || !Disposed(()=>shared.Value(0)) || !Disposed(()=>owner.Read()) || copyRead.Value(1)!=false)
                throw new InvalidOperationException("BooleanOwner owner disposal invalidation failed.");
        }
    }
    public static void NumericConversions()
    {
        foreach(double value in new[]{double.NaN,double.PositiveInfinity,double.NegativeInfinity,1.0,-1.0,0.25,-0.25,double.Epsilon,-double.Epsilon,double.MaxValue,-double.MaxValue})
            if(!BufferViewFixture.ConvertBoolean(value))throw new InvalidOperationException("Native bool nonzero semantics changed.");
        if(BufferViewFixture.ConvertBoolean(0.0) || BufferViewFixture.ConvertBoolean(-0.0))throw new InvalidOperationException("Native bool zero semantics changed.");
        double u64Upper=Math.ScaleB(1.0,64),i64Upper=Math.ScaleB(1.0,63);
        if(BufferViewFixture.ConvertUInt64(double.BitDecrement(u64Upper))!=18446744073709549568UL ||
           BufferViewFixture.ConvertUInt64(-0.999)!=0UL || !Argument(()=>BufferViewFixture.ConvertUInt64(u64Upper)) ||
           !Argument(()=>BufferViewFixture.ConvertUInt64(-1.0)))
            throw new InvalidOperationException("UInt64 exclusive upper/truncation boundary failed.");
        if(BufferViewFixture.ConvertInt64(-i64Upper)!=long.MinValue ||
           BufferViewFixture.ConvertInt64(double.BitDecrement(i64Upper))!=9223372036854774784L ||
           !Argument(()=>BufferViewFixture.ConvertInt64(i64Upper)) || !Argument(()=>BufferViewFixture.ConvertInt64(double.BitDecrement(-i64Upper))))
            throw new InvalidOperationException("Int64 exclusive upper/lower boundary failed.");
        if(BufferViewFixture.ConvertInt16(-32768.999)!=short.MinValue || BufferViewFixture.ConvertInt16(32767.999)!=short.MaxValue ||
           !Argument(()=>BufferViewFixture.ConvertInt16(32768.0)) || !Argument(()=>BufferViewFixture.ConvertInt16(-32769.0)))
            throw new InvalidOperationException("Int16 truncated boundary failed.");
        if(BufferViewFixture.ConvertUInt32(4294967295.9)!=uint.MaxValue || BufferViewFixture.ConvertUInt32(-0.9)!=0U ||
           !Argument(()=>BufferViewFixture.ConvertUInt32(4294967296.0)) || !Argument(()=>BufferViewFixture.ConvertUInt32(-1.0)))
            throw new InvalidOperationException("UInt32 truncated boundary failed.");
        if(BufferViewFixture.ConvertUInt8(255.9)!=byte.MaxValue || BufferViewFixture.ConvertUInt8(-0.9)!=0 ||
           !Argument(()=>BufferViewFixture.ConvertUInt8(256.0)) || !Argument(()=>BufferViewFixture.ConvertUInt8(-1.0)))
            throw new InvalidOperationException("UInt8 truncated boundary failed.");
        foreach(double value in new[]{double.NaN,double.PositiveInfinity,double.NegativeInfinity})
            if(!Argument(()=>BufferViewFixture.ConvertUInt64(value)) || !Argument(()=>BufferViewFixture.ConvertInt64(value)) ||
               !Argument(()=>BufferViewFixture.ConvertInt16(value)) || !Argument(()=>BufferViewFixture.ConvertUInt32(value)) ||
               !Argument(()=>BufferViewFixture.ConvertUInt8(value)))throw new InvalidOperationException("Nonfinite integer conversion was accepted.");
        if(BufferViewFixture.ConvertUInt64(42.9)!=42UL || !BufferViewFixture.ConvertBoolean(double.NaN))
            throw new InvalidOperationException("Conversion exception recovery failed.");
    }
    [MethodImpl(MethodImplOptions.NoInlining)]
    static (IDisposable View,Action Read,WeakReference Owner) Root0()
    {
        var owner=new Int16Owner();using var view=owner.Write();var shared=view.Share();
        return(shared,()=>{if(shared.Value(0)!=short.MinValue)throw new InvalidOperationException("Int16Owner retained view corrupted.");},new WeakReference(owner));
    }
    [MethodImpl(MethodImplOptions.NoInlining)]
    static (IDisposable View,Action Read,WeakReference Owner) Root1()
    {
        var owner=new UInt32Owner();using var view=owner.Write();var shared=view.Share();
        return(shared,()=>{if(shared.Value(0)!=0x80000007U)throw new InvalidOperationException("UInt32Owner retained view corrupted.");},new WeakReference(owner));
    }
    [MethodImpl(MethodImplOptions.NoInlining)]
    static (IDisposable View,Action Read,WeakReference Owner) Root2()
    {
        var owner=new UInt8Owner();using var view=owner.Write();var shared=view.Share();
        return(shared,()=>{if(shared.Value(0)!=(byte)128)throw new InvalidOperationException("UInt8Owner retained view corrupted.");},new WeakReference(owner));
    }
    [MethodImpl(MethodImplOptions.NoInlining)]
    static (IDisposable View,Action Read,WeakReference Owner) Root3()
    {
        var owner=new BooleanOwner();using var view=owner.Write();var shared=view.Share();
        return(shared,()=>{if(shared.Value(0)!=true)throw new InvalidOperationException("BooleanOwner retained view corrupted.");},new WeakReference(owner));
    }
    public static void Roots()
    {
        foreach(var factory in new Func<(IDisposable View,Action Read,WeakReference Owner)>[]{Root0,Root1,Root2,Root3})
        {
            var retained=factory();
            for(int n=0;n<2;n++){GC.Collect();GC.WaitForPendingFinalizers();}
            if(!retained.Owner.IsAlive)throw new InvalidOperationException("Shared scalar view lost its CLR root.");
            retained.Read();retained.View.Dispose();
            for(int n=0;n<3;n++){GC.Collect();GC.WaitForPendingFinalizers();GC.Collect();}
            if(retained.Owner.IsAlive)throw new InvalidOperationException("Disposed shared scalar view retained its CLR root.");
        }
    }
}
