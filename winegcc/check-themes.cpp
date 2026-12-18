#include <StdAfx.h>
#include <UI/Themes/ThemeFile.h>
#include <cstdio>

int wmain(int argc, wchar_t** argv)
{
    if (argc != 2) return 2;
    const auto builtins = ui::theme::LoadThemeDirectory(L"").themes.size();
    const auto catalog = ui::theme::LoadThemeDirectory(argv[1]);
    for (const auto& error : catalog.errors)
        std::printf("%ls: %ls\n", error.path.c_str(), error.message.c_str());
    std::printf("External themes: %zu, errors: %zu\n", catalog.themes.size() - builtins, catalog.errors.size());
    return catalog.errors.empty() && catalog.themes.size() > builtins ? 0 : 1;
}
