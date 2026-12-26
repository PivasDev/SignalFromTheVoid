#include "SFVReceiverComponent.h"
#include "AI/SFVWatchman.h"

#include "Anomaly/SFVAnomalyComponent.h"
#include "Engine/World.h"
#include "GameFramework/PlayerController.h"
#include "Player/SFVCharacter.h"
#include "Player/SFVPlayerController.h"
#include "SFVRelayPanel.h"
#include "SFVSignalTone.h"
#include "Interaction/SFVUsePoint.h"
#include "Engine/GameInstance.h"
#include "Narrative/SFVNarrativeSubsystem.h"

namespace SFVRelay
{
    // Display centres on L_Relay. Both panels face -X. Keep placement local to this episode.
    const FVector Intake(449, 160, 153);
    const FVector Archive(1984, -169, 153);
    const FName IntakeId(TEXT("Relay.Intake"));
    const FName ArchiveId(TEXT("Relay.Archive"));
}

USFVReceiverComponent::USFVReceiverComponent()
{
    PrimaryComponentTick.bCanEverTick = true;
    PrimaryComponentTick.TickGroup = TG_PostUpdateWork;
}

bool USFVReceiverComponent::SupportsWorld(const UWorld* World)
{
    if (!World) return false;
    const auto Path = USFVCheckpointSubsystem::ChapterPath(World);
    return Path == TEXT("/Game/SFV/Maps/L_Relay") || Path == TEXT("/Game/SFV/Maps/L_R17");
}

void USFVReceiverComponent::BeginPlay()
{
    Super::BeginPlay();
    const auto* PC = CastChecked<APlayerController>(GetOwner());
    if (PC->IsLocalController() && SupportsWorld(GetWorld()))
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
        ShiftGate = NewObject<USFVAnomalyComponent>(Panel);
        ShiftGate->SetupAttachment(Panel->GetRootComponent());
        ShiftGate->Probes = {{-5, -7, -10}, {-5, -7, 0}, {-5, -7, 10}};
        ShiftGate->OnChange.AddDynamic(this, &ThisClass::ShiftPanel);
        ShiftGate->RegisterComponent();
        Tone = NewObject<USFVSignalTone>(this);
        PersistentId = TEXT("Relay.Console");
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

bool USFVReceiverComponent::Capture(FSFVStateRecord& Out) const
{
    if (!IsReady() || Session.Remaining() > 0.f || Session.GetPhase() == ESFVPhase::Pending) return false;
    Out.Values.Add(TEXT("Phase"), int32(Session.GetPhase()));
    Out.Values.Add(TEXT("Dial"), Session.GetFrequency());
    Out.Values.Add(TEXT("Power"), Session.IsOn() ? 1 : 0);
    return true;
}

bool USFVReceiverComponent::CanApply(const FSFVStateRecord& Record) const
{
    const auto* Phase = Record.Values.Find(TEXT("Phase"));
    const auto* Dial = Record.Values.Find(TEXT("Dial"));
    const auto* Power = Record.Values.Find(TEXT("Power"));
    FSFVRelaySession Probe;
    return IsReady() && Phase && Dial && Power && Probe.RestoreStable(*Phase, *Dial, *Power);
}

void USFVReceiverComponent::ApplyRecord(const FSFVStateRecord& Record)
{
    if (!CanApply(Record)) return;
    Session.RestoreStable(Record.Values.FindChecked(TEXT("Phase")), Record.Values.FindChecked(TEXT("Dial")),
        Record.Values.FindChecked(TEXT("Power")));
    ShiftGate->ResetObservation(Session.GetPhase() == ESFVPhase::Compare || Session.GetPhase() == ESFVPhase::Complete);
    Panel->Apply(Session);
    Playing = ESFVRhythm::Silence;
    Pulse = INDEX_NONE;
    NextPulse = 0.f;
    RefreshSignal();
}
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
    if (Session.Perform(GetFocus(), true)) PublishPhase();
}

void USFVReceiverComponent::Interact(USFVUsePoint* Point, APlayerController* User)
{
    if (User != GetOwner() || !IsReady()) return;
    RefreshSignal();
    if (Point == ArchivePoint && Session.GetPhase() == ESFVPhase::Transmit && !ASFVWatchman::CanTransmit(User)) return;
    if (Session.Perform(PostFor(Point), false))
    {
        if (Session.GetPhase() == ESFVPhase::Pending) ShiftGate->Arm();
        if (Session.GetPhase() == ESFVPhase::Record)
            Tone->Latch(GetWorld(), Point->GetComponentLocation(), Panel);
        RefreshSignal();
        Panel->Apply(Session);
        PublishPhase();
    }
}

void USFVReceiverComponent::ShiftPanel()
{
    if (IsReady() && Session.TryShift())
    {
        Panel->Apply(Session);
        Tone->Latch(GetWorld(), IntakePoint->GetComponentLocation(), Panel);
        PublishPhase();
    }
}

void USFVReceiverComponent::PublishPhase()
{
    FSFVNarrativeEvent Event;
    switch (Session.GetPhase())
    {
    case ESFVPhase::Record: Event.Id = TEXT("Relay.Sealed"); break;
    case ESFVPhase::Transmit: Event.Id = TEXT("Relay.Recorded"); break;
    case ESFVPhase::Pending: Event.Id = TEXT("Relay.Transmitted"); break;
    case ESFVPhase::Compare: Event.Id = TEXT("Relay.Shifted"); break;
    case ESFVPhase::Silence: Event.Id = TEXT("Relay.Traced"); break;
    case ESFVPhase::Complete: Event.Id = TEXT("Relay.Complete"); break;
    default: return;
    }
    GetWorld()->GetGameInstance()->GetSubsystem<USFVNarrativeSubsystem>()->TryPublish(Event);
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
    Session.Advance(Delta, Player->IsFlashlightOn());
    UpdateSound(Delta);
    if (Before != Session.GetPhase()) PublishPhase();
}
