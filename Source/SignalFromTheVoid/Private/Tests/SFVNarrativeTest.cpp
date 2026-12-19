#if WITH_DEV_AUTOMATION_TESTS

#include "Misc/AutomationTest.h"
#include "Tests/AutomationCommon.h"
#include "Engine/World.h"
#include "Narrative/SFVNarrativeSubsystem.h"
#include "Engine/GameInstance.h"

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FSFVNarrativeTest, "SFV.Prototype.Narrative",
    EAutomationTestFlags::ClientContext | EAutomationTestFlags::ProductFilter)

bool FSFVNarrativeTest::RunTest(const FString& Parameters)
{
    UWorld* World = AutomationCommon::GetAnyGameWorld();
    if (!TestNotNull(TEXT("Running game world"), World)) return false;
    auto* Story = World->GetGameInstance()->GetSubsystem<USFVNarrativeSubsystem>();
    const auto Before = Story->Snapshot();
    FSFVNarrativeEvent First, Second, Alternative;
    First.Id = TEXT("Test.Found");
    Second.Id = TEXT("Test.Heard");
    Second.RequiresAll.Add(First.Id);
    Alternative.Id = TEXT("Test.Missed");
    Alternative.Excludes.Add(Second.Id);
    TestFalse(TEXT("Requires evidence"), Story->TryPublish(Second));
    TestTrue(TEXT("Publish found"), Story->TryPublish(First));
    TestFalse(TEXT("No duplicate"), Story->TryPublish(First));
    TestTrue(TEXT("Dependent event"), Story->TryPublish(Second));
    TestFalse(TEXT("Exclusive choice"), Story->TryPublish(Alternative));
    const auto Facts = Story->Snapshot();
    Story->Restore(Before);
    TestFalse(TEXT("Restore discards later fact"), Story->Has(Second.Id));
    Story->Restore(Facts);
    TestTrue(TEXT("Fact restored without refiring"), Story->Has(Second.Id) && !Story->TryPublish(Second));
    Story->Restore(Before);
    return true;
}

#endif
