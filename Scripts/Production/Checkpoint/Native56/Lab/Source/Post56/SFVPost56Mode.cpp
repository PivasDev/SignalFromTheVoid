#include "SFVPost56Mode.h"

#include "Components/CapsuleComponent.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "Modules/ModuleManager.h"

IMPLEMENT_PRIMARY_GAME_MODULE(FDefaultGameModuleImpl, Post56, "Post56");

ASFVPost56Mode::ASFVPost56Mode()
{
    DefaultPawnClass = ASFVPost56Walker::StaticClass();
}

ASFVPost56Walker::ASFVPost56Walker()
{
    // Standing dimensions and normal walking settings from the G02 contract.
    GetCapsuleComponent()->InitCapsuleSize(34.f, 88.f);
    BaseEyeHeight = 72.f;
    auto* Move = GetCharacterMovement();
    Move->MaxWalkSpeed = 220.f;
    Move->MaxAcceleration = 1500.f;
    Move->BrakingDecelerationWalking = 1800.f;
}
