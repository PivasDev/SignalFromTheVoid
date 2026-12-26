#include "SFVGameMode.h"
#include "AI/SFVWatchman.h"
#include "Save/SFVCheckpoint.h"
#include "Engine/World.h"
#include "Kismet/GameplayStatics.h"
#include "Sound/SoundWave.h"
#include "Graphics/SFVGraphicsSubsystem.h"

#include "Player/SFVCharacter.h"
#include "Player/SFVPlayerController.h"
#include "UI/SFVRelayHUD.h"
#include "Engine/GameInstance.h"
#include "Travel/SFVTravelSubsystem.h"

ASFVGameMode::ASFVGameMode()
{
    DefaultPawnClass = ASFVCharacter::StaticClass();
    PlayerControllerClass = ASFVPlayerController::StaticClass();
    HUDClass = ASFVRelayHUD::StaticClass();
}

AActor* ASFVGameMode::FindPlayerStart_Implementation(AController* Player, const FString& IncomingName)
{
    const auto* Travel = GetGameInstance()->GetSubsystem<USFVTravelSubsystem>();
    const FName Entrance = Travel->GetEntrance();
    return Super::FindPlayerStart_Implementation(Player, Entrance.IsNone() ? IncomingName : Entrance.ToString());
}

void ASFVGameMode::StartPlay()
{
    UWorld* World = GetWorld();
    const bool bStation = USFVCheckpointSubsystem::ChapterPath(World) == TEXT("/Game/SFV/Maps/L_R17");
    if (bStation)
    {
        World->SpawnActor<ASFVWatchman>(FVector(1550, 0, 96), FRotator(0, 180, 0));
        if (auto* Player = Cast<ASFVPlayerController>(World->GetFirstPlayerController()))
            Player->QuickSlot = TEXT("R17Quick");
    }
    Super::StartPlay();
    if (!bStation) return;

    if (auto* Bed = LoadObject<USoundWave>(nullptr, TEXT("/Game/SFV/R17/Audio/SW_Station.SW_Station")))
        UGameplayStatics::PlaySound2D(World, Bed, .32f);
    if (World->WorldType == EWorldType::Game)
    {
        auto* Graphics = GetGameInstance()->GetSubsystem<USFVGraphicsSubsystem>();
        if (Graphics->Preview(Graphics->Preset(ESFVGraphicsPreset::Balanced))) Graphics->Confirm();
    }
}
