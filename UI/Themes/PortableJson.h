#pragma once
#include <nlohmann/json.hpp>
#include <stdexcept>

namespace ui::theme {
inline std::string JsonUtf8(std::wstring_view text) {
    if (text.empty())
        return {};
    if (text.size() > INT_MAX)
        throw std::length_error("JSON input");
    const int n = WideCharToMultiByte(CP_UTF8, WC_ERR_INVALID_CHARS, text.data(),
                                      static_cast<int>(text.size()), nullptr, 0, nullptr, nullptr);
    std::string result(n, 0);
    if (!n || !WideCharToMultiByte(CP_UTF8, WC_ERR_INVALID_CHARS, text.data(), static_cast<int>(text.size()),
                                   result.data(), n, nullptr, nullptr))
        throw std::invalid_argument("Invalid UTF-16");
    return result;
}

inline std::wstring JsonWide(const std::string &text) {
    if (text.empty())
        return {};
    if (text.size() > INT_MAX)
        throw std::length_error("JSON string");
    const int n = MultiByteToWideChar(CP_UTF8, MB_ERR_INVALID_CHARS, text.data(),
                                      static_cast<int>(text.size()), nullptr, 0);
    std::wstring result(n, 0);
    if (!n || !MultiByteToWideChar(CP_UTF8, MB_ERR_INVALID_CHARS, text.data(), static_cast<int>(text.size()),
                                   result.data(), n))
        throw std::invalid_argument("Invalid UTF-8");
    return result;
}

struct JsonArray {
    nlohmann::json value;
    uint32_t Size() const { return static_cast<uint32_t>(value.size()); }
    std::wstring GetStringAt(uint32_t i) const { return JsonWide(value.at(i).get<std::string>()); }
};

struct JsonObject {
    nlohmann::json value;

    static bool TryParse(std::wstring_view text, JsonObject &out) {
        out.value = nlohmann::json::parse(JsonUtf8(text), nullptr, false);
        return out.value.is_object();
    }
    bool HasKey(std::wstring_view key) const { return value.contains(JsonUtf8(key)); }
    JsonObject GetNamedObject(std::wstring_view key) const {
        const auto &item = value.at(JsonUtf8(key));
        if (!item.is_object())
            throw std::invalid_argument("Expected object");
        return {item};
    }
    JsonArray GetNamedArray(std::wstring_view key) const {
        const auto &item = value.at(JsonUtf8(key));
        if (!item.is_array())
            throw std::invalid_argument("Expected array");
        return {item};
    }
    std::wstring GetNamedString(std::wstring_view key) const {
        return JsonWide(value.at(JsonUtf8(key)).get<std::string>());
    }
    bool GetNamedBoolean(std::wstring_view key) const { return value.at(JsonUtf8(key)).get<bool>(); }
    double GetNamedNumber(std::wstring_view key) const {
        const auto &item = value.at(JsonUtf8(key));
        if (!item.is_number())
            throw std::invalid_argument("Expected number");
        return item.get<double>();
    }
};
} // namespace ui::theme
