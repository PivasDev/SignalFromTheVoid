#if WITH_EDITOR && WITH_DEV_AUTOMATION_TESTS
#include "Misc/AutomationTest.h"
#include "Tests/AutomationEditorCommon.h"
#include "Editor.h"
#include "EngineUtils.h"
#include "SFVPostMode.h"

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FPostWalkTest, "Post01.Walk",
    EAutomationTestFlags::EditorContext | EAutomationTestFlags::EngineFilter)

DEFINE_LATENT_AUTOMATION_COMMAND_TWO_PARAMETER(FPostWait, FAutomationTestBase*, Test, double, Deadline);
bool FPostWait::Update()
{
    if (GEditor->PlayWorld)
    {
        for (TActorIterator<ASFVInspector> It(GEditor->PlayWorld); It; ++It)
        {
            if (!It->bRoute && It->Checks>0)
            {
                Test->TestEqual(TEXT("No blocked legs or failed probes"),It->Blocked,0);
                return true;
            }
        }
    }
    if (FPlatformTime::Seconds()<Deadline) return false;
    Test->AddError(TEXT("Post01 route did not finish in PIE (pass -PostRoute)"));
    return true;
}

bool FPostWalkTest::RunTest(const FString& Parameters)
{
    ADD_LATENT_AUTOMATION_COMMAND(FEditorLoadMap(TEXT("/Game/SFV/Post01/L_Post01")));
    ADD_LATENT_AUTOMATION_COMMAND(FStartPIECommand(false));
    ADD_LATENT_AUTOMATION_COMMAND(FPostWait(this,FPlatformTime::Seconds()+120));
    ADD_LATENT_AUTOMATION_COMMAND(FEndPlayMapCommand());
    return true;
}
#endif
