#if WITH_DEV_AUTOMATION_TESTS

#include "AssetRegistry/IAssetRegistry.h"
#include "Misc/AutomationTest.h"
#include "Misc/FileHelper.h"
#include "Misc/PackageName.h"
#include "Misc/Paths.h"

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FSFVAssetPipelineTest, "SFV.Prototype.Assets",
    EAutomationTestFlags::ClientContext | EAutomationTestFlags::ProductFilter)

bool FSFVAssetPipelineTest::RunTest(const FString& Parameters)
{
    auto* Registry = IAssetRegistry::Get();
    if (!TestNotNull(TEXT("Asset registry"), Registry)) return false;
    Registry->WaitForCompletion();

#if WITH_EDITOR
    // The source manifest stays outside the game. Compare against disk, not a loaded PIE copy.
    TArray<FString> Rows;
    const auto Manifest = FPaths::ProjectDir() / TEXT("docs/ASSET_MANIFEST.csv");
    if (!FFileHelper::LoadFileToStringArray(Rows, *Manifest) || Rows.Num() < 2)
    {
        AddError(TEXT("Missing or empty docs/ASSET_MANIFEST.csv"));
        return false;
    }
    for (int32 Index = 1; Index < Rows.Num(); ++Index)
    {
        TArray<FString> Columns;
        if (Rows[Index].ParseIntoArray(Columns, TEXT(","), false) != 3)
        {
            AddError(FString::Printf(TEXT("Invalid manifest row %d"), Index + 1));
            continue;
        }
        const auto& Package = Columns[0];
        const FSoftObjectPath Path(Package + TEXT(".") + FPackageName::GetShortName(Package));
        const auto Asset = Registry->GetAssetByObjectPath(Path, true);
        if (!Asset.IsValid()) AddError(TEXT("Missing asset ") + Package);
        else TestEqual(Package, Asset.AssetClassPath.GetAssetName().ToString(), Columns[1]);
    }
#endif

    TArray<FAssetData> Assets;
    Registry->GetAssetsByPath(TEXT("/Game/SFV"), Assets, true, true);
    if (!TestTrue(TEXT("Registered SFV packages"), !Assets.IsEmpty())) return false;
    TSet<FName> Checked;
    for (const auto& Asset : Assets)
    {
        if (Asset.IsRedirector()) AddError(TEXT("Redirector ") + Asset.PackageName.ToString());
        if (Checked.Contains(Asset.PackageName)) continue;
        Checked.Add(Asset.PackageName);
        TArray<FName> Dependencies;
        Registry->GetDependencies(Asset.PackageName, Dependencies, UE::AssetRegistry::EDependencyCategory::Package,
            UE::AssetRegistry::EDependencyQuery::Hard);
        for (const auto Dependency : Dependencies)
        {
            const FString Path = Dependency.ToString();
            if (Path.StartsWith(TEXT("/Game/")) && !FPackageName::DoesPackageExist(Path))
                AddError(Asset.PackageName.ToString() + TEXT(" references missing package ") + Path);
        }
    }
    AddInfo(FString::Printf(TEXT("Validated %d registered SFV packages"), Checked.Num()));
    return true;
}

#endif
