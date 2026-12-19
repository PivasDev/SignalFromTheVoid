#include "SFVReceiverComponent.h"

#include "Camera/PlayerCameraManager.h"
#include "Engine/World.h"
#include "GameFramework/PlayerController.h"
#include "Player/SFVCharacter.h"
#include "SFVRelayPanel.h"
#include "SFVSignalTone.h"

namespace SFVRelay
{
    // Display centres on L_Relay. Both panels face -X. Keep placement local to this episode.
    const FVector Intake(449, 160, 153);
    const FVector Archive(1984, -169, 153);
    constexpr float Reach = 185.f;
    constexpr float SafeDistance = 300.f;
}

USFVReceiverComponent::USFVReceiverComponent()
{
    PrimaryComponentTick.bCanEverTick = true;
    PrimaryComponentTick.TickGroup = TG_PostUpdateWork;
}

void USFVReceiverComponent::BeginPlay()
{
    Super::BeginPlay();
    const auto* PC = CastChecked<APlayerController>(GetOwner());
    if (PC->IsLocalController() && GetWorld()->GetMapName().EndsWith(TEXT("L_Relay")))
    {
        Panel = GetWorld()->SpawnActor<ASFVRelayPanel>(SFVRelay::Intake, FRotator::ZeroRotator);
        Tone = NewObject<USFVSignalTone>(this);
    }
    SetComponentTickEnabled(IsReady());
}

void USFVReceiverComponent::EndPlay(const EEndPlayReason::Type Reason)
{
    if (IsReady()) Panel->Destroy();
    Panel = nullptr;
    Super::EndPlay(Reason);
}

bool USFVReceiverComponent::IsReady() const { return IsValid(Panel); }
void USFVReceiverComponent::Toggle() { if (IsReady()) Session.Toggle(); }
void USFVReceiverComponent::TuneUp() { Session.Tune(1); }
void USFVReceiverComponent::TuneDown() { Session.Tune(-1); }
void USFVReceiverComponent::Record() { Session.Perform(GetFocus(), true); }

void USFVReceiverComponent::Interact()
{
    if (IsReady() && Session.Perform(GetFocus(), false)) Panel->Apply(Session);
}

bool USFVReceiverComponent::ClearPath(const FVector& Eye, const FVector& Target) const
{
    const auto* PC = CastChecked<APlayerController>(GetOwner());
    return !GetWorld()->LineTraceTestByChannel(Eye, Target, ECC_Visibility,
        FCollisionQueryParams(SCENE_QUERY_STAT(SFVPanelVisibility), false, PC->GetPawn()));
}

ESFVPost USFVReceiverComponent::GetFocus() const
{
    const auto* PC = CastChecked<APlayerController>(GetOwner());
    if (!IsReady() || !PC->GetPawn()) return ESFVPost::None;

    FVector Eye;
    FRotator View;
    PC->GetPlayerViewPoint(Eye, View);
    const auto InReach = [&](const FVector& Target)
    {
        const FVector Delta = Target - Eye;
        return Delta.X > 0. && Delta.SizeSquared() <= FMath::Square(SFVRelay::Reach)
            && FVector::DotProduct(View.Vector(), Delta.GetSafeNormal()) >= .90
            && ClearPath(Eye, Target);
    };
    if (InReach(SFVRelay::Intake)) return ESFVPost::Intake;
    if (InReach(SFVRelay::Archive)) return ESFVPost::Archive;
    return ESFVPost::None;
}

float USFVReceiverComponent::GetBearing() const
{
    const auto* PC = CastChecked<APlayerController>(GetOwner());
    FVector Eye;
    FRotator View;
    PC->GetPlayerViewPoint(Eye, View);
    const FVector& Target = Session.GetSource() == ESFVPost::Intake ? SFVRelay::Intake : SFVRelay::Archive;
    return FRotator::NormalizeAxis((Target - Eye).Rotation().Yaw - View.Yaw);
}

bool USFVReceiverComponent::MayShift() const
{
    const auto* PC = CastChecked<APlayerController>(GetOwner());
    if (!PC->PlayerCameraManager) return false;
    FVector Eye;
    FRotator View;
    PC->GetPlayerViewPoint(Eye, View);
    if (FVector::DistSquared(Eye, SFVRelay::Intake) < FMath::Square(SFVRelay::SafeDistance)) return false;

    // Protect the entire moving strip near viewport edges. A visible end vetoes the shift.
    int32 Width, Height;
    PC->GetViewportSize(Width, Height);
    const bool bHasViewport = Width > 0 && Height > 0;
    for (double Z : {-10., 0., 10.})
    {
        const FVector Point = SFVRelay::Intake + FVector(-5, -7, Z);
        if (FVector::DotProduct(View.Vector(), Point - Eye) <= 0.) continue;
        FVector2D Pixel;
        if (bHasViewport && PC->ProjectWorldLocationToScreen(Point, Pixel, true)
            && (Pixel.X < -Width * .04 || Pixel.X > Width * 1.04
             || Pixel.Y < -Height * .05 || Pixel.Y > Height * 1.05)) continue;
        if (ClearPath(Eye, Point)) return false;
    }
    return true;
}

void USFVReceiverComponent::UpdateSound(float Delta)
{
    const ESFVRhythm Live = Session.Live();
    if (Playing != Live)
    {
        Playing = Live;
        Pulse = INDEX_NONE;
        NextPulse = 0.f;
    }
    if (Live == ESFVRhythm::Silence) return;
    NextPulse -= Delta;
    if (NextPulse <= 0.f)
    {
        Pulse = (Pulse + 1) % 3;
        Tone->Play(GetWorld(), Pulse == (Live == ESFVRhythm::ShortShortLong ? 2 : 0));
        NextPulse = Pulse == 2 ? 1.1f : .4f;
    }
}

void USFVReceiverComponent::TickComponent(float Delta, ELevelTick TickType, FActorComponentTickFunction* TickFunction)
{
    Super::TickComponent(Delta, TickType, TickFunction);
    auto* Player = CastChecked<APlayerController>(GetOwner())->GetPawn<ASFVCharacter>();
    if (!IsReady() || !Player) return;
    LastFocus = GetFocus();
    Player->UpdateInspectionLight(LastFocus != ESFVPost::None, Delta);
    const ESFVPhase Before = Session.GetPhase();
    Session.Advance(Delta, Before == ESFVPhase::Pending && MayShift(), Player->IsFlashlightOn());
    if (Before != Session.GetPhase()) Panel->Apply(Session);
    UpdateSound(Delta);
}
