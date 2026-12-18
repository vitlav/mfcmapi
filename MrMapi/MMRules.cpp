#include <StdAfx.h>
#include <MrMapi/MMRules.h>
#include <MrMapi/mmcli.h>
#include <MrMapi/MMAcls.h>
#include <core/utility/error.h>
#include <core/utility/csv.h>
// Fails on text that cannot convert to UTF-8, such as a lone surrogate, so the report is not written with replacement characters.
static _Check_return_ HRESULT ValidateReportText(const std::wstring& text)
{
	if (text.empty()) return S_OK;
	if (text.size() > static_cast<size_t>(INT_MAX)) return WC_H(HRESULT_FROM_WIN32(ERROR_FILE_TOO_LARGE));
	return WC_B(WideCharToMultiByte(
		CP_UTF8, WC_ERR_INVALID_CHARS, text.data(), static_cast<int>(text.size()), nullptr, 0, nullptr, nullptr));
}

// Structural characters are ASCII and never appear inside a multibyte UTF-8 sequence.
static std::string IndentJson(const std::string& compact)
{
	std::string result;
	result.reserve(compact.size() * 2);
	size_t depth = 0;
	auto inString = false;
	const auto newline = [&] {
		result += '\n';
		result.append(depth * 2, ' ');
	};

	for (size_t i = 0; i < compact.size(); ++i)
	{
		const auto c = compact[i];
		if (inString)
		{
			result += c;
			if (c == '\\' && i + 1 < compact.size())
				result += compact[++i];
			else if (c == '"')
				inString = false;
			continue;
		}

		switch (c)
		{
		case '"':
			inString = true;
			result += c;
			break;
		case '{':
		case '[':
			result += c;
			if (i + 1 < compact.size() && (compact[i + 1] == '}' || compact[i + 1] == ']'))
			{
				result += compact[++i];
			}
			else
			{
				++depth;
				newline();
			}

			break;
		case '}':
		case ']':
			--depth;
			newline();
			result += c;
			break;
		case ',':
			result += c;
			newline();
			break;
		case ':':
			result += ": ";
			break;
		default:
			result += c;
			break;
		}
	}

	result += '\n';
	return result;
}

// Validation above rejects malformed UTF-16. Escape non-ASCII UTF-16 code
// units directly, including both halves of a supplementary character.
static void Quote(std::string& out, const std::wstring& value)
{
	static constexpr char hex[] = "0123456789abcdef";
	out += '"';
	for (const auto c : value)
	{
		if (c < 0x20 || c >= 0x7f)
		{
			out += "\\u";
			for (int shift = 12; shift >= 0; shift -= 4) out += hex[(c >> shift) & 15];
		}
		else
		{
			if (c == '"' || c == '\\') out += '\\';
			out += static_cast<char>(c);
		}
	}
	out += '"';
}

static void ReportValue(std::string& out, const char* property, ULONG tag, const mapi::RuleReportValue& value)
{
	out += "{\"property\":\"";
	out += property;
	out += "\",\"tag\":";
	Quote(out, strings::format(L"0x%08X", tag));
	if (value.status != S_OK)
	{
		out += ",\"status\":";
		Quote(out, strings::format(L"0x%08X", value.status));
	}
	out += ",\"value\":";
	if (SUCCEEDED(value.status))
	{
		Quote(out, value.raw);
		if (!value.decoded.empty())
		{
			out += ",\"decoded\":";
			Quote(out, value.decoded);
		}
	}
	else out += "null";
	out += '}';
}

_Check_return_ HRESULT
FormatRulesReport(const std::vector<mapi::RuleReportRow>& rows, HRESULT tableStatus, _Out_ std::string& json)
{
	json.clear();
	for (const auto& row : rows)
	{
		for (const auto value : {&row.id, &row.name, &row.provider, &row.sequence, &row.state})
		{
			if (FAILED(value->status)) continue;
			const auto rawResult = ValidateReportText(value->raw);
			if (FAILED(rawResult)) return rawResult;
			const auto decodedResult = ValidateReportText(value->decoded);
			if (FAILED(decodedResult)) return decodedResult;
		}
	}

	std::string report = "{\"schemaVersion\":1,\"scope\":\"standard-rule metadata only\",\"complete\":";
	report += tableStatus == S_OK ? "true" : "false";
	if (tableStatus != S_OK)
	{
		report += ",\"tableStatus\":";
		Quote(report, strings::format(L"0x%08X", tableStatus));
	}
	report += ",\"rules\":[";
	for (const auto& row : rows)
	{
		if (&row != &rows.front()) report += ',';
		report += "{\"id\":";
		ReportValue(report, "PR_RULE_ID", PR_RULE_ID, row.id);
		report += ",\"name\":";
		ReportValue(report, "PR_RULE_NAME", CHANGE_PROP_TYPE(PR_RULE_NAME, PT_UNICODE), row.name);
		report += ",\"provider\":";
		ReportValue(report, "PR_RULE_PROVIDER", CHANGE_PROP_TYPE(PR_RULE_PROVIDER, PT_UNICODE), row.provider);
		report += ",\"sequence\":";
		ReportValue(report, "PR_RULE_SEQUENCE", PR_RULE_SEQUENCE, row.sequence);
		report += ",\"state\":";
		ReportValue(report, "PR_RULE_STATE", PR_RULE_STATE, row.state);
		report += '}';
	}
	report += "]}";
	json = IndentJson(report);
	return S_OK;
}

void DoRules(_In_opt_ LPMAPIFOLDER lpFolder) { DumpExchangeTable(PR_RULES_TABLE, lpFolder); }

_Check_return_ HRESULT DoRulesReport(_In_opt_ LPMAPIFOLDER folder, const std::wstring& path)
{
	std::vector<mapi::RuleReportRow> rows;
	LPEXCHANGEMODIFYTABLE exchange = nullptr;
	LPMAPITABLE table = nullptr;
	auto tableStatus = folder ? WC_MAPI(folder->OpenProperty(
									PR_RULES_TABLE,
									const_cast<LPGUID>(&IID_IExchangeModifyTable),
									0,
									MAPI_DEFERRED_ERRORS,
									reinterpret_cast<LPUNKNOWN*>(&exchange)))
							  : MAPI_E_NOT_FOUND;
	if (tableStatus == S_OK && !exchange) tableStatus = MAPI_E_CALL_FAILED;
	if (tableStatus == S_OK) tableStatus = WC_MAPI(exchange->GetTable(0, &table));
	if (tableStatus == S_OK && !table) tableStatus = MAPI_E_CALL_FAILED;
	if (tableStatus == S_OK) tableStatus = mapi::ReadRuleReportRows(table, rows);
	if (table) table->Release();
	if (exchange) exchange->Release();

	std::string json;
	auto result = FormatRulesReport(rows, tableStatus, json);
	if (SUCCEEDED(result)) result = csv::Write(path, json);
	if (SUCCEEDED(result) && tableStatus != S_OK) result = FAILED(tableStatus) ? tableStatus : MAPI_E_CALL_FAILED;
	if (FAILED(result)) wprintf_s(L"Rules report incomplete or not written: 0x%08lX\n", result);
	return result;
}
