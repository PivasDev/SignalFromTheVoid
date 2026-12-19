#include "SFVReceiverComponent.h"

#include "Camera/PlayerCameraManager.h"
#include "Engine/World.h"
#include "GameFramework/PlayerController.h"
#include "Player/SFVCharacter.h"
#include "Player/SFVPlayerController.h"
#include "SFVRelayPanel.h"
#include "SFVSignalTone.h"
#include "Interaction/SFVUsePoint.h"

namespace SFVRelay
{
    // Display centres on L_Relay. Both panels face -X. Keep placement local to this episode.
    const FVector Intake(449, 160, 153);
    const FVector Archive(1984, -169, 153);
    const FName IntakeId(TEXT("Relay.Intake"));
    const FName ArchiveId(TEXT("Relay.Archive"));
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
        if (!Panel)
        {
            SetComponentTickEnabled(false);
            return;
        }
        const auto AddPoint = [this](const FVector& Position)
        {
            auto* Point = NewObject<USFVUsePoint>(Panel);
            Point->SetWorldLocationAndRotation(Position, FRotator(0, 180, 0));
            Point->bDimFlashlight = true;
            Point->OnUsed.AddDynamic(this, &ThisClass::Interact);
            Point->RegisterComponent();
            return Point;
        };
        IntakePoint = AddPoint(SFVRelay::Intake);
        ArchivePoint = AddPoint(SFVRelay::Archive);
        const auto AddEmitter = [this](USFVUsePoint* Mount, FName Id, int32 Frequency)
        {
            auto* Emitter = NewObject<USFVSignalEmitter>(Panel);
            Emitter->SetupAttachment(Mount);
            Emitter->SourceId = Id;
            Emitter->Frequency = Frequency;
            Emitter->RegisterComponent();
        };
        AddEmitter(IntakePoint, SFVRelay::IntakeId, FSFVRelaySession::IntakeFrequency);
        AddEmitter(ArchivePoint, SFVRelay::ArchiveId, FSFVRelaySession::ArchiveFrequency);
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
void USFVReceiverComponent::Toggle()
{
    if (!IsReady()) return;
    Session.Toggle();
    RefreshSignal();
}

void USFVReceiverComponent::TuneUp() { Session.Tune(1); RefreshSignal(); }
void USFVReceiverComponent::TuneDown() { Session.Tune(-1); RefreshSignal(); }
void USFVReceiverComponent::Record()
{
    RefreshSignal();
    Session.Perform(GetFocus(), true);
}

void USFVReceiverComponent::Interact(USFVUsePoint* Point, APlayerController* User)
{
    if (User != GetOwner() || !IsReady()) return;
    RefreshSignal();
    if (Session.Perform(PostFor(Point), false))
    {
        RefreshSignal();
        Panel->Apply(Session);
    }
}

bool USFVReceiverComponent::ClearPath(const FVector& Eye, const FVector& Target) const
{
    const auto* PC = CastChecked<APlayerController>(GetOwner());
    return !GetWorld()->LineTraceTestByChannel(Eye, Target, ECC_Visibility,
        FCollisionQueryParams(SCENE_QUERY_STAT(SFVPanelVisibility), false, PC->GetPawn()));
}

ESFVPost USFVReceiverComponent::GetFocus() const
{
    auto* PC = CastChecked<APlayerController>(GetOwner());
    return PostFor(GetWorld()->GetSubsystem<USFVInteractionSubsystem>()->Resolve(PC));
}

ESFVPost USFVReceiverComponent::PostFor(const USFVUsePoint* Point) const
{
    if (!Point || !IsReady()) return ESFVPost::None;
    if (Point == IntakePoint) return ESFVPost::Intake;
    if (Point == ArchivePoint) return ESFVPost::Archive;
    return ESFVPost::None;
}

void USFVReceiverComponent::RefreshSignal()
{
    if (!Session.IsOn())
    {
        Reading = {};
        Session.Receive(ESFVPost::None);
        return;
    }
    const auto* PC = CastChecked<APlayerController>(GetOwner());
    FVector Eye;
    FRotator View;
    PC->GetPlayerViewPoint(Eye, View);
    Reading = GetWorld()->GetSubsystem<USFVSignalField>()->Scan(Eye, View.Yaw, Session.GetFrequency());
    Session.Receive(Reading.SourceId == SFVRelay::IntakeId ? ESFVPost::Intake :
        Reading.SourceId == SFVRelay::ArchiveId ? ESFVPost::Archive : ESFVPost::None);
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
    if (Session.IsOn()) RefreshSignal();
    LastFocus = PostFor(CastChecked<ASFVPlayerController>(GetOwner())->GetFocusedPoint());
    const ESFVPhase Before = Session.GetPhase();
    Session.Advance(Delta, Before == ESFVPhase::Pending && MayShift(), Player->IsFlashlightOn());
    if (Before != Session.GetPhase()) Panel->Apply(Session);
    UpdateSound(Delta);
}
