#include "SFVPowerPanel.h"

#include "GameFramework/PlayerController.h"

#define LOCTEXT_NAMESPACE "SFVPowerPanel"

namespace SFVPower
{
    const FName Main(TEXT("Main"));
    const FName Comms(TEXT("Comms"));
    const FName Light(TEXT("Light"));
    const FName Tripped(TEXT("Tripped"));
    constexpr int32 Capacity = 10;
    constexpr int32 CommsLoad = 6;
    constexpr int32 LightLoad = 7;

    int32 Demand(const FSFVStateRecord& Record)
    {
        return (Record.Values.FindRef(Comms) ? CommsLoad : 0)
            + (Record.Values.FindRef(Light) ? LightLoad : 0);
    }
}

USFVPowerPanelState::USFVPowerPanelState()
{
    State.Values.Add(SFVPower::Main, 0);
    State.Values.Add(SFVPower::Comms, 0);
    State.Values.Add(SFVPower::Light, 0);
    State.Values.Add(SFVPower::Tripped, 0);
}

bool USFVPowerPanelState::Capture(FSFVStateRecord& Out) const
{
    return CanApply(State) && Super::Capture(Out);
}

bool USFVPowerPanelState::CanApply(const FSFVStateRecord& Record) const
{
    if (Record.Values.Num() != 4) return false;
    for (const FName Key : {SFVPower::Main, SFVPower::Comms, SFVPower::Light, SFVPower::Tripped})
    {
        const int32* Value = Record.Values.Find(Key);
        if (!Value || (*Value != 0 && *Value != 1)) return false;
    }
    // A disconnected feeder may be overloaded. Energizing it must trip immediately.
    return !Record.Values.FindRef(SFVPower::Main) || Record.Values.FindRef(SFVPower::Tripped)
        || SFVPower::Demand(Record) <= SFVPower::Capacity;
}

ASFVPowerPanel::ASFVPowerPanel()
{
    SetRootComponent(CreateDefaultSubobject<USceneComponent>(TEXT("Mount")));
    State = CreateDefaultSubobject<USFVPowerPanelState>(TEXT("State"));
    const auto MakePoint = [this](FName Name, double Y, const FText& Prompt)
    {
        auto* Point = CreateDefaultSubobject<USFVUsePoint>(Name);
        Point->SetupAttachment(GetRootComponent());
        Point->SetRelativeLocation(FVector(0., Y, 0.));
        Point->Reach = 200.f;
        Point->MinCosine = .97f;
        Point->Prompt = Prompt;
        return Point;
    };
    Main = MakePoint(SFVPower::Main, -54., LOCTEXT("MainOn", "Включить ввод"));
    Comms = MakePoint(SFVPower::Comms, -18., LOCTEXT("CommsOn", "Включить связь (6)"));
    Light = MakePoint(SFVPower::Light, 18., LOCTEXT("LightOn", "Включить свет и замок (7)"));
    ResetPoint = MakePoint(TEXT("ResetPoint"), 54., LOCTEXT("Reset", "Заменить вставку и сбросить защиту"));
}

void ASFVPowerPanel::BeginPlay()
{
    // A placed panel can start with both switches latched. Trip before BP reads the outputs.
    if (IsMainOn() && GetDemand() > GetCapacity())
        State->State.Values.Add(SFVPower::Tripped, 1);
    if (!State->CanApply(State->State))
    {
        UE_LOG(LogTemp, Warning, TEXT("SFV: invalid initial feeder %s, disconnecting"), *State->PersistentId.ToString());
        State->State = GetDefault<USFVPowerPanelState>()->State;
    }
    Super::BeginPlay();
    State->OnRestored.AddDynamic(this, &ThisClass::NotifyRestored);
    NotifyRestored();
}

void ASFVPowerPanel::NotifyRestored()
{
    // All outputs read the applied record directly, independent of listener order.
    OnPowerChanged.Broadcast(true);
}

bool ASFVPowerPanel::IsMainOn() const
{
    return State->State.Values.FindRef(SFVPower::Main) != 0;
}

bool ASFVPowerPanel::IsCommsOn() const
{
    return State->State.Values.FindRef(SFVPower::Comms) != 0;
}

bool ASFVPowerPanel::IsLightOn() const
{
    return State->State.Values.FindRef(SFVPower::Light) != 0;
}

bool ASFVPowerPanel::IsTripped() const
{
    return State->State.Values.FindRef(SFVPower::Tripped) != 0;
}

bool ASFVPowerPanel::HasCommsPower() const
{
    return IsMainOn() && !IsTripped() && IsCommsOn();
}

bool ASFVPowerPanel::HasLightPower() const
{
    return IsMainOn() && !IsTripped() && IsLightOn();
}

int32 ASFVPowerPanel::GetDemand() const
{
    return SFVPower::Demand(State->State);
}

int32 ASFVPowerPanel::GetCapacity() const
{
    return SFVPower::Capacity;
}

bool ASFVPowerPanel::IsControlReady(const USFVUsePoint* Point) const
{
    return IsValid(Point) && Point->bEnabled
        && (Point == Main || Point == Comms || Point == Light || Point == ResetPoint)
        && !State->PersistentId.IsNone() && State->CanApply(State->State);
}

bool ASFVPowerPanel::IsActionAvailable(const USFVUsePoint* Point) const
{
    if (!IsControlReady(Point)) return false;
    return Point != ResetPoint || (IsTripped() && !IsMainOn() && GetDemand() <= GetCapacity());
}

FText ASFVPowerPanel::ActionHint(const USFVUsePoint* Point) const
{
    if (!IsControlReady(Point)) return LOCTEXT("Unavailable", "Щит недоступен");
    if (Point == ResetPoint)
    {
        if (!IsTripped()) return LOCTEXT("Intact", "Вставка исправна");
        if (IsMainOn()) return LOCTEXT("Disconnect", "Для замены отключите ввод");
        if (GetDemand() > GetCapacity()) return LOCTEXT("Reduce", "Сначала отключите одну нагрузку");
        return Point->Prompt;
    }
    if (Point == Main && IsMainOn()) return LOCTEXT("MainOff", "Отключить ввод");
    if (Point == Comms && IsCommsOn()) return LOCTEXT("CommsOff", "Отключить связь (6)");
    if (Point == Light && IsLightOn()) return LOCTEXT("LightOff", "Отключить свет и замок (7)");

    const int32 Added = Point == Comms ? SFVPower::CommsLoad : Point == Light ? SFVPower::LightLoad : 0;
    if (!IsTripped() && (Point == Main || IsMainOn()) && GetDemand() + Added > GetCapacity())
        return FText::Format(LOCTEXT("Overload", "{0} · сработает защита"), Point->Prompt);
    if (Point == Main && IsTripped()) return LOCTEXT("Tripped", "Включить ввод · защита не сброшена");
    return Point->Prompt;
}

float ASFVPowerPanel::ActionHoldSeconds(const USFVUsePoint* Point) const
{
    return Point == ResetPoint ? .65f : 0.f;
}

bool ASFVPowerPanel::PerformAction(USFVUsePoint* Point, APlayerController* User)
{
    if (!IsActionAvailable(Point)) return false;
    auto& Values = State->State.Values;
    if (Point == ResetPoint)
    {
        Values.FindChecked(SFVPower::Tripped) = 0;
    }
    else
    {
        const FName Key = Point == Main ? SFVPower::Main : Point == Comms ? SFVPower::Comms : SFVPower::Light;
        int32& Position = Values.FindChecked(Key);
        Position = 1 - Position;
        if (IsMainOn() && GetDemand() > GetCapacity()) Values.FindChecked(SFVPower::Tripped) = 1;
    }
    OnPowerChanged.Broadcast(false);
    if (IsValid(this) && IsValid(Point)) Point->OnUsed.Broadcast(Point, User);
    return true;
}

#undef LOCTEXT_NAMESPACE
