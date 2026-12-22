#pragma once
#include <algorithm>
#include <cstdint>
#include <type_traits>

#if defined(MRMAPI) && defined(_USE_32BIT_TIME_T)
// MinGW x86 uses 32-bit timestamps for _wstati64, but MrMAPI passes a _stat64.
#include <sys/stat.h>
inline int _wstati64(const wchar_t* path, struct _stat64* info)
{
    return _wstat64(path, info);
}
#endif

// The MSVC CRT and SAL provide these names, the MinGW 20230614 headers do not.
#ifndef RSIZE_MAX
#define RSIZE_MAX (SIZE_MAX >> 1)
#endif
#ifndef _NODISCARD
#define _NODISCARD [[nodiscard]]
#endif
#ifndef _Pre_null_
#define _Pre_null_
#endif
// MinGW disables legacy SAL __in for GNU C++ because of libstdc++ parameter names.
#if defined(_LIBCPP_VERSION) && !defined(__in)
#define __in _In_
#endif
using _CoreCrtSecureSearchSortCompareFunction = int (__cdecl *)(void*, const void*, const void*);

// Keep Windows-style unqualified calls usable without min/max macros.
// Return a value for mixed arithmetic arguments to avoid dangling references.
using std::min;
using std::max;
template<class A, class B>
    requires (std::is_arithmetic_v<A> && std::is_arithmetic_v<B> && !std::is_same_v<A,B>)
constexpr auto min(A a, B b) { return std::min<std::common_type_t<A,B>>(a,b); }
template<class A, class B>
    requires (std::is_arithmetic_v<A> && std::is_arithmetic_v<B> && !std::is_same_v<A,B>)
constexpr auto max(A a, B b) { return std::max<std::common_type_t<A,B>>(a,b); }

// Smart View compares a parsed size with the remaining buffer length.
namespace smartview { template<class T> class blockT; }
template<class T, class U>
    requires (std::is_arithmetic_v<T> && std::is_arithmetic_v<U>)
constexpr auto min(const smartview::blockT<T>& a, U b) { return min(a.getData(), b); }
