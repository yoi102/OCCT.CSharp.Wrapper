#pragma once

#include <cmath>
#include <limits>
#include <stdexcept>
#include <type_traits>

namespace OCCTBinding
{
// C++ floating-to-integer conversion is undefined outside the truncated
// destination range. Reject that domain before calling the original ctor.
template<class Target, class Source>
void RequireDefinedScalarConversion(Source value)
{
  // Boolean conversion is defined for all floating values, including NaN
  // and infinities: only positive and negative zero become false.
  if constexpr (std::is_integral_v<Target> && !std::is_same_v<Target, bool>
                && std::is_floating_point_v<Source>)
  {
    const long double truncated = std::trunc(static_cast<long double>(value));
    // Use the exact, exclusive power-of-two boundary. Casting UInt64::max
    // to MSVC long double rounds it up to 2^64 and would admit undefined
    // conversion of that value. digits excludes the sign bit.
    const long double upper = std::ldexp(1.0L, std::numeric_limits<Target>::digits);
    const long double lower = std::is_signed_v<Target> ? -upper : 0.0L;
    if (!std::isfinite(truncated)
        || truncated < lower || truncated >= upper)
      throw std::invalid_argument("Vector component is outside the defined integral conversion range.");
  }
  else if constexpr (std::is_floating_point_v<Target> && std::is_floating_point_v<Source>)
  {
    const long double scalar = static_cast<long double>(value);
    if (std::isfinite(scalar)
        && (scalar < -static_cast<long double>(std::numeric_limits<Target>::max())
            || scalar > static_cast<long double>(std::numeric_limits<Target>::max())))
      throw std::invalid_argument("Vector component is outside the defined floating conversion range.");
  }
}

template<class Target, unsigned Extent, class Vector>
void RequireDefinedVectorConversion(const Vector& value)
{
  for (unsigned index = 0; index < Extent; ++index)
    RequireDefinedScalarConversion<Target>(value[index]);
}
}
