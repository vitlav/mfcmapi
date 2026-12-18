#pragma once
#include <algorithm>
#include <type_traits>
template <class A, class B> auto GuiMin(A a, B b) { return std::min<std::common_type_t<A, B>>(a, b); }
template <class A, class B> auto GuiMax(A a, B b) { return std::max<std::common_type_t<A, B>>(a, b); }
