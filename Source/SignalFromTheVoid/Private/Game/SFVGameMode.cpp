#include "SFVGameMode.h"

#include "Player/SFVCharacter.h"
#include "Player/SFVPlayerController.h"
#include "UI/SFVRelayHUD.h"

ASFVGameMode::ASFVGameMode()
{
    DefaultPawnClass = ASFVCharacter::StaticClass();
    PlayerControllerClass = ASFVPlayerController::StaticClass();
    HUDClass = ASFVRelayHUD::StaticClass();
}
