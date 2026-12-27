#ifndef OCCT_EXCEPTION_STORAGE_I
#define OCCT_EXCEPTION_STORAGE_I
%{
#include "BindingExceptionStorage.hxx"
%}
%define OCCT_EXCEPTION_AUTO_EXCEPTION(TraceAction)
  OCCTBinding::ExceptionStorageGuard exceptionStorageGuard;
  OCCT_AUTO_EXCEPTION(TraceAction)
%enddef
%define OCCT_EXCEPTION_CONSTRUCTOR_EXCEPTION(TraceAction)
  OCCTBinding::ExceptionStorageGuard exceptionStorageGuard;
  OCCT_AUTO_CONSTRUCTOR_EXCEPTION(TraceAction)
%enddef
%define OCCT_EXCEPTION_DESTRUCTOR_EXCEPTION
  OCCTBinding::ExceptionStorageGuard exceptionStorageGuard;
  OCCT_AUTO_DESTRUCTOR_EXCEPTION
%enddef
#endif
