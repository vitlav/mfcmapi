#include <StdAfx.h>
#include <MrMapi/MMRules.h>
#include <cstdio>

int wmain(int, wchar_t**)
{
	std::string json;
	if (FormatRulesReport({}, S_OK, json) != S_OK) return 1;
	auto write = [&](const char* path) {
		FILE* file = fopen(path, "wb");
		if (!file) return false;
		const auto size = fwrite(json.data(), 1, json.size(), file);
		return fclose(file) == 0 && size == json.size();
	};
	if (!write("empty.json")) return 2;
	mapi::RuleReportRow row;
	row.name = {S_OK, L"\"\\\r\n\t\u042f\U0001F600", std::wstring(L"x\0y", 3)};
	row.id = {S_FALSE, L"123", {}};
	if (FormatRulesReport({row, row}, E_FAIL, json) != S_OK || !write("partial.json")) return 3;
	row.name.raw = std::wstring(1, static_cast<wchar_t>(0xd800));
	if (SUCCEEDED(FormatRulesReport({row}, S_OK, json)) || !json.empty()) return 4;
	return 0;
}
