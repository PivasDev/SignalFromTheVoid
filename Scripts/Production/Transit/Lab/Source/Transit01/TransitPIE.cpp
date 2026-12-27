#if WITH_EDITOR && WITH_DEV_AUTOMATION_TESTS
#include "Misc/AutomationTest.h"
#include "Tests/AutomationEditorCommon.h"
#include "Editor.h"
#include "EngineUtils.h"
#include "SFVTransitMode.h"

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FTransitWalkTest, "Transit01.Path",
    EAutomationTestFlags::EditorContext | EAutomationTestFlags::EngineFilter)

DEFINE_LATENT_AUTOMATION_COMMAND_TWO_PARAMETER(FTransitWait, FAutomationTestBase*, Test, double, Deadline);
bool FTransitWait::Update()
{
    if (GEditor->PlayWorld)
    {
        for (TActorIterator<ASFVTransitWalker> It(GEditor->PlayWorld); It; ++It)
        {
            if (It->bDone && It->Checks>0)
            {
                Test->TestEqual(TEXT("No blocked legs or failed probes"),It->Errors,0);
                return true;
            }
        }
    }
    if (FPlatformTime::Seconds()<Deadline) return false;
    Test->AddError(TEXT("Transit01 route did not finish in PIE (pass -TransitRoute)"));
    return true;
}

bool FTransitWalkTest::RunTest(const FString& Parameters)
{
    ADD_LATENT_AUTOMATION_COMMAND(FEditorLoadMap(TEXT("/Game/SFV/Production/Chapter01/Transit/Maps/L_TransitTest")));
    ADD_LATENT_AUTOMATION_COMMAND(FStartPIECommand(false));
    ADD_LATENT_AUTOMATION_COMMAND(FTransitWait(this,FPlatformTime::Seconds()+120));
    ADD_LATENT_AUTOMATION_COMMAND(FEndPlayMapCommand());
    return true;
}
#endif
