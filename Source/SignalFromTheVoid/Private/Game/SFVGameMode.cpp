#include "SFVGameMode.h"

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
