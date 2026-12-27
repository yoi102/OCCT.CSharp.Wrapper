// Built with a different target architecture; never called by the consumer.
#if defined(_WIN32)
#define PROBE_EXPORT __declspec(dllexport)
#else
#define PROBE_EXPORT __attribute__((visibility("default")))
#endif
extern "C" PROBE_EXPORT int WrongArchitectureProbe() { return static_cast<int>(sizeof(void*)); }
