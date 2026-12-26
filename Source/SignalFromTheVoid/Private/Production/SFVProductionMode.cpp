#include "SFVProductionMode.h"

#include "Player/SFVExplorer.h"
#include "Player/SFVOperator.h"
#include "UI/SFVProductionHUD.h"

ASFVProductionMode::ASFVProductionMode()
{
    DefaultPawnClass = ASFVExplorer::StaticClass();
    PlayerControllerClass = ASFVOperator::StaticClass();
    GameStateClass = ASFVRunState::StaticClass();
    HUDClass = ASFVProductionHUD::StaticClass();
}

void ASFVProductionMode::InitGameState()
{
    Super::InitGameState();
    GetGameState<ASFVRunState>()->ChapterId = ChapterId;
}

void ASFVProductionMode::StartPlay()
{
    Super::StartPlay();
    GetGameState<ASFVRunState>()->Phase = ESFVRunPhase::Playing;
}
