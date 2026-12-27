# Loaded native module collector fixture

Source only; not compiled or run. This independent net10.0 executable links the
same collector as Production.Consumer and needs no OCCT package. After validation
resumes, run on each actual target OS/RID and save a new result file:

```text
<dotnet> run --project tests/LoadedModuleCollection -c Release -- <new-absolute-report.json>
```

It compares the loader's actual CoreCLR image with the runtime directory and
checks full Unix symlink resolution. Production.Consumer separately checks all
ABI-called OCCT bridges, actual paths/hashes, duplicate names and undeclared
OCCT libraries after its business cases. This fixture does not prove that any
OCCT module or package works.
