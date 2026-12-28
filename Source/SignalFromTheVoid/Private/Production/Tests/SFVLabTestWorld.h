#pragma once

#if WITH_DEV_AUTOMATION_TESTS

#include "Engine/Engine.h"
#include "Engine/World.h"
#include "Misc/App.h"
#include "Misc/AutomationTest.h"
#include "Misc/CommandLine.h"
#include "Misc/Parse.h"
#include "Production/Lab/SFVLabMode.h"
#include "Tests/AutomationCommon.h"

namespace SFVLabTest
{
    // A standalone client already has the game world. The editor must first start isolated PIE.
    inline bool QueueContract(FAutomationTestBase& Test, TFunction<void(UWorld*)> Check)
    {
        FString UserDir;
        if (!FParse::Param(FCommandLine::Get(), TEXT("SFVLabQA"))
            || !FParse::Value(FCommandLine::Get(), TEXT("UserDir="), UserDir) || UserDir.IsEmpty())
        {
            Test.AddError(TEXT("Contracts require -SFVLabQA and a separate -UserDir."));
            return false;
        }
#if WITH_EDITOR
        if (GIsEditor && FApp::IsUnattended() && !GEngine->GetCurrentPlayWorld()
            && !AutomationOpenMap(TEXT("/Engine/Maps/Entry")))
        {
            Test.AddError(TEXT("Cannot start Entry in PIE."));
            return false;
        }
#endif
        // AutomationOpenMap queues map loading. At world time zero GetPlayerViewPoint may
        // still return the controller's pose instead of the player camera.
        Test.AddCommand(new FFunctionLatentCommand(
            [&Test, Check = MoveTemp(Check), Deadline = FPlatformTime::Seconds() + 60.]()
            {
                UWorld* World = AutomationCommon::GetAnyGameWorld();
                if (World && (World->WorldType == EWorldType::Game || World->WorldType == EWorldType::PIE)
                    && World->GetAuthGameMode<ASFVLabMode>() && World->HasBegunPlay()
                    && World->GetTimeSeconds() > 0.f && World->GetFirstPlayerController())
                {
                    Check(World);
                    return true;
                }
                if (FPlatformTime::Seconds() < Deadline) return false;
                Test.AddError(TEXT("Timed out waiting for the first playable frame of Entry Lab."));
                return true;
            }));
        return true;
    }
}

#endif
