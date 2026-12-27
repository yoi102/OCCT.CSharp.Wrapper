#include <windows.h>
#include <psapi.h>
#include <EGL/egl.h>
#include <EGL/eglext.h>
#include <EGL/eglext_angle.h>
#include <GLES3/gl3.h>
#include <zlib.h>
#include <tcl.h>
#include <algorithm>
#include <array>
#include <fstream>
#include <iomanip>
#include <iostream>
#include <stdexcept>
#include <string>
#include <vector>

static void Require(bool value, const char* message) {
  if (!value) throw std::runtime_error(message);
}

static std::string Utf8(const wchar_t* value) {
  int count = WideCharToMultiByte(CP_UTF8, 0, value, -1, nullptr, 0, nullptr, nullptr);
  Require(count > 0, "Cannot encode module path");
  std::vector<char> bytes(static_cast<size_t>(count));
  Require(WideCharToMultiByte(CP_UTF8, 0, value, -1, bytes.data(), count, nullptr, nullptr) == count,
          "Cannot encode module path");
  return std::string(bytes.data());
}

int main(int argc, char** argv) {
  try {
    Require(argc == 2, "Supply a new report path");
    Require(!std::ifstream(argv[1]).good(), "Report path already exists");
    Require(std::string(zlibVersion()) == "1.3.1", "zlib version differs");
    std::vector<unsigned char> input(65536);
    for (size_t i = 0; i < input.size(); ++i) input[i] = static_cast<unsigned char>((i * 17) % 251);
    uLongf compressedSize = compressBound(static_cast<uLong>(input.size()));
    std::vector<unsigned char> compressed(compressedSize);
    Require(compress2(compressed.data(), &compressedSize, input.data(), static_cast<uLong>(input.size()), Z_BEST_COMPRESSION) == Z_OK,
            "Fresh zlib compression failed");
    std::vector<unsigned char> restored(input.size());
    uLongf restoredSize = static_cast<uLongf>(restored.size());
    Require(uncompress(restored.data(), &restoredSize, compressed.data(), compressedSize) == Z_OK &&
            restoredSize == input.size() && restored == input, "Fresh zlib round trip failed");

    Tcl_FindExecutable(argv[0]);
    Tcl_Interp* interpreter = Tcl_CreateInterp();
    Require(interpreter != nullptr, "Tcl_CreateInterp failed");
    if (Tcl_Init(interpreter) != TCL_OK) throw std::runtime_error(Tcl_GetStringResult(interpreter));
    Require(Tcl_Eval(interpreter,
      "set x [encoding convertto utf-8 [subst {OCCT \\u4e2d\\u6587}]]; "
      "if {[zlib decompress [zlib compress $x]] ne $x} {error {Tcl zlib mismatch}}") == TCL_OK,
      "Fresh Tcl/zlib compatibility failed");

    auto getDisplay = reinterpret_cast<PFNEGLGETPLATFORMDISPLAYEXTPROC>(eglGetProcAddress("eglGetPlatformDisplayEXT"));
    Require(getDisplay != nullptr, "ANGLE platform display extension missing");
    const EGLint displayAttributes[] = {
      EGL_PLATFORM_ANGLE_TYPE_ANGLE, EGL_PLATFORM_ANGLE_TYPE_D3D11_ANGLE,
      EGL_PLATFORM_ANGLE_DEVICE_TYPE_ANGLE, EGL_PLATFORM_ANGLE_DEVICE_TYPE_D3D_WARP_ANGLE, EGL_NONE};
    EGLDisplay display = getDisplay(EGL_PLATFORM_ANGLE_ANGLE, EGL_DEFAULT_DISPLAY, displayAttributes);
    Require(display != EGL_NO_DISPLAY, "Explicit ANGLE D3D11 WARP display unavailable");
    EGLint major = 0, minor = 0;
    Require(eglInitialize(display, &major, &minor) == EGL_TRUE, "ANGLE display initialization failed");
    Require(eglBindAPI(EGL_OPENGL_ES_API) == EGL_TRUE, "Cannot bind OpenGL ES API");
    const EGLint configAttributes[] = {
      EGL_SURFACE_TYPE, EGL_PBUFFER_BIT, EGL_RENDERABLE_TYPE, EGL_OPENGL_ES3_BIT_KHR,
      EGL_RED_SIZE, 8, EGL_GREEN_SIZE, 8, EGL_BLUE_SIZE, 8, EGL_ALPHA_SIZE, 8, EGL_NONE};
    EGLConfig config{};
    EGLint count = 0;
    Require(eglChooseConfig(display, configAttributes, &config, 1, &count) == EGL_TRUE && count == 1,
            "Required ES3 pbuffer config unavailable");
    const EGLint surfaceAttributes[] = {EGL_WIDTH, 16, EGL_HEIGHT, 16, EGL_NONE};
    const EGLint contextAttributes[] = {EGL_CONTEXT_CLIENT_VERSION, 3, EGL_NONE};
    std::string renderer, version;
    for (int iteration = 0; iteration < 100; ++iteration) {
      EGLSurface surface = eglCreatePbufferSurface(display, config, surfaceAttributes);
      Require(surface != EGL_NO_SURFACE, "Cannot create pbuffer");
      EGLContext context = eglCreateContext(display, config, EGL_NO_CONTEXT, contextAttributes);
      Require(context != EGL_NO_CONTEXT, "Cannot create ES3 context");
      Require(eglMakeCurrent(display, surface, surface, context) == EGL_TRUE, "Cannot bind ES3 context");
      const auto* rawRenderer = glGetString(GL_RENDERER);
      const auto* rawVersion = glGetString(GL_VERSION);
      Require(rawRenderer && rawVersion, "GL renderer/version missing");
      renderer = reinterpret_cast<const char*>(rawRenderer);
      version = reinterpret_cast<const char*>(rawVersion);
      Require(version.find("OpenGL ES 3.") != std::string::npos, "Selected context is not ES3");
      glViewport(0, 0, 16, 16);
      glDisable(GL_DITHER);
      glClearColor(0.25f, 0.5f, 0.75f, 1.0f);
      glClear(GL_COLOR_BUFFER_BIT);
      glFinish();
      std::array<unsigned char, 4> pixel{};
      glReadPixels(8, 8, 1, 1, GL_RGBA, GL_UNSIGNED_BYTE, pixel.data());
      Require(glGetError() == GL_NO_ERROR, "ES3 clear/readback failed");
      Require(pixel[0] >= 63 && pixel[0] <= 65 && pixel[1] >= 127 && pixel[1] <= 129 &&
              pixel[2] >= 190 && pixel[2] <= 192 && pixel[3] == 255, "ES3 pixel mismatch");
      Require(eglMakeCurrent(display, EGL_NO_SURFACE, EGL_NO_SURFACE, EGL_NO_CONTEXT) == EGL_TRUE,
              "Cannot detach context");
      Require(eglDestroyContext(display, context) == EGL_TRUE && eglDestroySurface(display, surface) == EGL_TRUE,
              "ES3 context/surface destruction failed");
    }
    Require(eglTerminate(display) == EGL_TRUE, "Display termination failed");
    Tcl_DeleteInterp(interpreter);
    Tcl_Finalize();
    std::array<HMODULE, 1024> modules{};
    DWORD needed = 0;
    Require(EnumProcessModules(GetCurrentProcess(), modules.data(), static_cast<DWORD>(sizeof(modules)), &needed) != FALSE &&
            needed <= sizeof(modules), "Cannot enumerate native modules");
    std::ofstream report(argv[1]);
    report << "{\"status\":\"passed\",\"backend\":\"D3D11_WARP\",\"iterations\":100,\"renderer\":"
           << std::quoted(renderer) << ",\"version\":" << std::quoted(version) << ",\"modules\":[";
    bool first = true;
    for (size_t i = 0; i < needed / sizeof(HMODULE); ++i) {
      std::array<wchar_t, 32768> path{};
      Require(GetModuleFileNameW(modules[i], path.data(), static_cast<DWORD>(path.size())) != 0, "Cannot get native path");
      if (!first) report << ',';
      first = false;
      report << std::quoted(Utf8(path.data()));
    }
    report << "]}\n";
    report.close();
    Require(report.good(), "Cannot save qualification report");
    std::cout << "PASS fresh ANGLE ES3 D3D11 WARP pixels/lifecycle and fresh Tcl/zlib compatibility\n";
    return 0;
  } catch (const std::exception& error) {
    std::cerr << error.what() << '\n';
    return 1;
  }
}
