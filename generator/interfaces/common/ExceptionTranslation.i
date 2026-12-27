#ifndef OCCT_EXCEPTION_TRANSLATION_I
#define OCCT_EXCEPTION_TRANSLATION_I
%{
#include <Standard_Failure.hxx>
#include <Standard_OutOfRange.hxx>
#include <Standard_OutOfMemory.hxx>
#include <Standard_DomainError.hxx>
#include <Standard_NullObject.hxx>
#include <Standard_TypeMismatch.hxx>
#include <stdexcept>
#include <new>
#include "BindingOwnerErrors.hxx"
%}

// Shared by actions and the independently emitted argument/result typemaps.
%define OCCT_AUTO_CATCH
  catch (const OCCTBinding::InvalidatedProxy& error) {
    SWIG_CSharpSetPendingException(SWIG_CSharpInvalidOperationException, error.what());
    return $null;
  } catch (const Standard_OutOfRange& error) {
    SWIG_CSharpSetPendingExceptionArgument(SWIG_CSharpArgumentOutOfRangeException, error.what(), "index");
    OCCT_MarkNativeStandardFailure(error);
    return $null;
  } catch (const Standard_TypeMismatch& error) {
    SWIG_CSharpSetPendingException(SWIG_CSharpInvalidCastException, error.what());
    OCCT_MarkNativeStandardFailure(error);
    return $null;
  } catch (const Standard_NullObject& error) {
    SWIG_CSharpSetPendingException(SWIG_CSharpInvalidOperationException, error.what());
    OCCT_MarkNativeStandardFailure(error);
    return $null;
  } catch (const Standard_DomainError& error) {
    SWIG_CSharpSetPendingExceptionArgument(SWIG_CSharpArgumentException, error.what(), "value");
    OCCT_MarkNativeStandardFailure(error);
    return $null;
  } catch (const Standard_OutOfMemory& error) {
    SWIG_CSharpSetPendingException(SWIG_CSharpOutOfMemoryException, error.what());
    OCCT_MarkNativeStandardFailure(error);
    return $null;
  } catch (const Standard_Failure& error) {
    SWIG_CSharpSetPendingException(SWIG_CSharpInvalidOperationException, error.what());
    OCCT_MarkNativeStandardFailure(error);
    return $null;
  } catch (const std::invalid_argument& error) {
    SWIG_CSharpSetPendingExceptionArgument(SWIG_CSharpArgumentException, error.what(), "value");
    return $null;
  } catch (const std::bad_alloc& error) {
    SWIG_CSharpSetPendingException(SWIG_CSharpOutOfMemoryException, error.what());
    return $null;
  } catch (const std::exception& error) {
    SWIG_CSharpSetPendingException(SWIG_CSharpApplicationException, error.what());
    return $null;
  } catch (...) {
    SWIG_CSharpSetPendingException(SWIG_CSharpApplicationException, "Unknown native exception");
    return $null;
  }
%enddef
%include "ExceptionCallbacks.i"
#endif
