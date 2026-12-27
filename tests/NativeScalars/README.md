# Native scalar fixture (not executed)

After verification resumes, use the same captured SWIG, CMake and compiler as the
production RID. Create new output directories; do not write generated files here.

```text
<swig> -c++ -csharp -namespace ScalarChecks -dllimport OCCT.ScalarFixture -Igenerator/interfaces -outdir <new-generated-directory> -o <new-generated-directory>/Scalars_wrap.cxx tests/NativeScalars/Scalars.i
<cmake> -S tests/NativeScalars -B <new-native-build> -DSCALAR_GENERATED_ROOT=<absolute-generated-directory> -DCMAKE_BUILD_TYPE=Release
<cmake> --build <new-native-build> --config Release
<dotnet> run --project tests/NativeScalars -c Release -p:ScalarGeneratedRoot=<absolute-generated-directory> -p:ScalarNativeRoot=<actual-native-bin-directory>
```

The source covers native long width, signed/unsigned values, const references,
mutable references, copy-back after exceptions, Windows out-of-range values,
LP64 64-bit extrema, and an ordinary call after failure. It is a bridge contract
fixture, not OCCT API coverage or production module validation.
