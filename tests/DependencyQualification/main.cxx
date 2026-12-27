#include <windows.h>
#include <psapi.h>
#include <ft2build.h>
#include FT_FREETYPE_H
#include <vtkNew.h>
#include <vtkPoints.h>
#include <vtkPolyData.h>
#include <vtkRenderer.h>
#include <vtkVersion.h>
#include <fstream>
#include <iomanip>
#include <iostream>
#include <stdexcept>
#include <string>
#include <vector>
// Tk's Windows X11 compatibility headers define Success/None/Status macros.
// Parse the C++ library headers before bringing those native C macros in.
#include <tcl.h>
#include <tk.h>

static void Require(bool success, const char* message) {
  if (!success) throw std::runtime_error(message);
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
    Require(argc == 2, "Supply a new loaded-module report path");
    Tcl_FindExecutable(argv[0]);
    Tcl_Interp* interp = Tcl_CreateInterp();
    Require(interp != nullptr, "Tcl_CreateInterp failed");
    if (Tcl_Init(interp) != TCL_OK) throw std::runtime_error(Tcl_GetStringResult(interp));
    const char* tclVersion = Tcl_GetVar(interp, "tcl_patchLevel", TCL_GLOBAL_ONLY);
    Require(tclVersion != nullptr && std::string(tclVersion) == "8.6.16", "Tcl version differs");
    if (Tk_Init(interp) != TCL_OK) throw std::runtime_error(Tcl_GetStringResult(interp));
    const char* script = R"tcl(
      wm withdraw .
      if {$tk_patchLevel ne "8.6.16"} {error "Tk version differs"}
      set input "OCCT \u4f9d\u8d56 \U0001f642"
      set bytes [encoding convertto utf-8 $input]
      if {[encoding convertfrom utf-8 [zlib decompress [zlib compress $bytes]]] ne $input} {error "zlib round trip differs"}
      set recovered [catch {error controlled-dependency-error} message]
      if {!$recovered || $message ne "controlled-dependency-error"} {error "Tcl error recovery differs"}
      if {[expr {6*7}] != 42} {error "Tcl recovery call failed"}
      destroy .
    )tcl";
    if (Tcl_Eval(interp, script) != TCL_OK) throw std::runtime_error(Tcl_GetStringResult(interp));
    Tcl_DeleteInterp(interp);
    FT_Library library = nullptr;
    Require(FT_Init_FreeType(&library) == 0, "FreeType initialization failed");
    FT_Int major, minor, patch;
    FT_Library_Version(library, &major, &minor, &patch);
    Require(major == 2 && minor == 13 && patch == 3, "FreeType version differs");
    Require(FT_Done_FreeType(library) == 0, "FreeType shutdown failed");
    Require(std::string(vtkVersion::GetVTKVersion()).rfind("9.3.", 0) == 0, "VTK version differs");
    {
      vtkNew<vtkPoints> points;
      points->InsertNextPoint(1.0, 2.0, 3.0);
      vtkNew<vtkPolyData> poly;
      poly->SetPoints(points);
      Require(poly->GetNumberOfPoints() == 1 && poly->GetPoint(0)[2] == 3.0, "VTK data path failed");
      vtkNew<vtkRenderer> renderer;
      renderer->SetBackground(0.1, 0.2, 0.3);
      Require(renderer->GetBackground()[1] == 0.2, "VTK rendering object failed");
    }
    std::vector<HMODULE> modules(1024);
    DWORD size = 0;
    Require(EnumProcessModules(GetCurrentProcess(), modules.data(), static_cast<DWORD>(modules.size()*sizeof(HMODULE)), &size),
            "Cannot enumerate loaded modules");
    Require(size <= modules.size()*sizeof(HMODULE), "Module inventory buffer is too small");
    std::ofstream output(argv[1], std::ios::out | std::ios::binary);
    Require(output.good(), "Cannot write module report");
    output << "{\"status\":\"passed\",\"modules\":[";
    bool comma = false;
    for (size_t index = 0; index < size/sizeof(HMODULE); ++index) {
      wchar_t path[32768];
      DWORD count = GetModuleFileNameW(modules[index], path, 32768);
      Require(count > 0 && count < 32768, "Cannot read module path");
      if (comma) output << ',';
      output << std::quoted(Utf8(path));
      comma = true;
    }
    output << "]}";
    output.close();
    Require(output.good(), "Cannot finish module report");
    Tcl_Finalize();
    std::cout << "PASS Tcl/Tk 8.6.16 init, hidden Tk lifecycle, Unicode/zlib round trip, error recovery; "
              << "FreeType 2.13.3 lifetime; VTK " << vtkVersion::GetVTKVersion()
              << " data and rendering objects. No physical rendering claim.\n";
    return 0;
  } catch (const std::exception& error) {
    std::cerr << error.what() << '\n';
    return 1;
  }
}
