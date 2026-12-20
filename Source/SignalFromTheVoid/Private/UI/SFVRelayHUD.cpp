#include "SFVRelayHUD.h"

#include "Engine/Canvas.h"
#include "Engine/Engine.h"
#include "Engine/Font.h"
#include "GameFramework/PlayerController.h"
#include "Player/SFVCharacter.h"
#include "Player/SFVPlayerController.h"
#include "Interaction/SFVUsePoint.h"
#include "Audio/SFVAudioSubsystem.h"
#include "Engine/World.h"
#include "Signal/SFVReceiverComponent.h"

#define LOCTEXT_NAMESPACE "SFVRelay"

namespace SFVDisplay
{
    const FLinearColor Background(.004f, .011f, .014f, .91f);
    const FLinearColor Ink(.88f, .92f, .86f);
    const FLinearColor Cold(.32f, .83f, .79f);
    const FLinearColor Warm(1.f, .54f, .19f);
    const FLinearColor Dim(.35f, .48f, .47f);

    FText Bearing(float Angle)
    {
        if (FMath::Abs(Angle) > 145.f) return LOCTEXT("Behind", "сзади");
        if (Angle > 16.f) return LOCTEXT("Right", "справа");
        if (Angle < -16.f) return LOCTEXT("Left", "слева");
        return LOCTEXT("Front", "впереди");
    }

    FText Prompt(const FSFVRelaySession& S, ESFVPost Focus, bool bLightOn)
    {
        switch (S.ActionAt(Focus))
        {
        case ESFVAction::Seal: return LOCTEXT("Seal", "E    Опломбировать рычаг 01");
        case ESFVAction::Record: return LOCTEXT("Record", "R    Записать ритм пульта 01");
        case ESFVAction::Transmit: return LOCTEXT("Transmit", "E    Передать запись в архив 02");
        case ESFVAction::Submit: return LOCTEXT("Submit", "E    Подтвердить ритм в эфире     /     Сверьте его с рычагом");
        default: break;
        }
        switch (S.GetPhase())
        {
        case ESFVPhase::Seal:
            return LOCTEXT("Start", "Подойдите к пульту справа от прохода 01     /     ПКМ    Декодер");
        case ESFVPhase::Record:
            if (!S.IsOn()) return LOCTEXT("Open", "ПКМ    Включить декодер у пульта 01");
            return LOCTEXT("TuneIntake", "У пульта 01 найдите его частоту и запишите ритм");
        case ESFVPhase::Transmit:
            if (!S.IsOn()) return LOCTEXT("Reopen", "В архиве 02 включите декодер     /     ПКМ");
            return LOCTEXT("TuneArchive", "Пульт слева от решётки 02     /     Найдите частоту архива");
        case ESFVPhase::Pending:
            return LOCTEXT("Pending", "Передача     /     Держитесь вдали от 01, спиной к пульту");
        case ESFVPhase::Compare:
            if (S.Remaining() > 0.f)
                return S.TimedOut() ? LOCTEXT("Retry", "Линия обнаружена. Повторите подтверждение.")
                    : LOCTEXT("Mismatch", "Ритм отклонён. Сверьте длину штрихов рядом с рычагом.");
            if (!S.IsOn()) return LOCTEXT("Inspect", "Проверьте пломбу 01     /     ПКМ    Декодер");
            return LOCTEXT("Return", "Сверьте оба канала с положением рычага на пульте 01");
        case ESFVPhase::Silence:
        {
            const FText Action = !bLightOn ? LOCTEXT("OnlyRadio", "Выключите декодер [ПКМ]")
                : !S.IsOn() ? LOCTEXT("OnlyLamp", "Погасите фонарь [F]")
                : LOCTEXT("Both", "Выключите фонарь [F] и декодер [ПКМ]");
            return FText::Format(LOCTEXT("Quiet", "Поиск оператора   /   {0} с     {1}"),
                FText::AsNumber(FMath::CeilToInt(S.Remaining())), Action);
        }
        case ESFVPhase::Complete:
            return LOCTEXT("End", "Акт Р-17    /    Людей вывели 12. Голоса оставили на линии.    /    Конец связи");
        default: return FText::GetEmpty();
        }
    }
}

void ASFVRelayHUD::DrawHUD()
{
    Super::DrawHUD();
    using namespace SFVDisplay;
    if (!Canvas || !PlayerOwner || !GEngine) return;
    const auto* Controller = Cast<ASFVPlayerController>(PlayerOwner);
    if (Controller)
    {
        const FText Notice = Controller->CurrentNotice();
        if (!Notice.IsEmpty())
        {
            float Width, Height;
            GetTextSize(Notice.ToString(), Width, Height, GEngine->GetLargeFont());
            DrawRect(Background, 25, 25, Width + 24, Height + 12);
            DrawText(Notice.ToString(), Ink, 37, 31, GEngine->GetLargeFont());
        }
    }
    const auto* Point = Controller ? Controller->GetFocusedPoint() : nullptr;
    const FText Caption = GetWorld()->GetSubsystem<USFVAudioSubsystem>()->CurrentCaption();
    if (!Caption.IsEmpty())
    {
        float Width, Height;
        GetTextSize(Caption.ToString(), Width, Height, GEngine->GetLargeFont());
        const float Left = (Canvas->SizeX - Width) * .5f;
        const float Top = Canvas->SizeY * .73f;
        DrawRect(Background, Left - 12, Top - 6, Width + 24, Height + 12);
        DrawText(Caption.ToString(), Ink, Left, Top, GEngine->GetLargeFont());
    }
    if (Point && !Point->Prompt.IsEmpty())
    {
        DrawText(FText::Format(LOCTEXT("UsePoint", "E    {0}"), Point->Prompt).ToString(),
            Ink, Canvas->SizeX * .05f, Canvas->SizeY * .9f, GEngine->GetLargeFont());
        return;
    }
    const auto* Receiver = PlayerOwner->FindComponentByClass<USFVReceiverComponent>();
    if (!Receiver || !Receiver->IsReady()) return;

    const auto& S = Receiver->GetSession();
    const float Scale = FMath::Min(Canvas->SizeX / 1280.f, Canvas->SizeY / 720.f);
    if (Scale <= 0.f) return;
    UFont* Font = GEngine->GetLargeFont();
    if (!Font) return;
    float W, H;
    GetTextSize(TEXT("Рм"), W, H, Font);
    const float FontScale = 20.f * Scale / FMath::Max(H, 1.f);
    const float Base = Canvas->SizeY - 30.f * Scale;
    const auto Rect = [&](float X, float Y, float Width, float Height, const FLinearColor& Color)
    {
        DrawRect(Color, X * Scale, Base + Y * Scale, Width * Scale, Height * Scale);
    };
    const auto Print = [&](const FText& Text, float X, float Y, const FLinearColor& Color)
    {
        DrawText(Text.ToString(), Color, X * Scale, Base + Y * Scale, Font, FontScale);
    };
    const ESFVPost Focus = Receiver->DisplayFocus();
    const auto* Player = PlayerOwner->GetPawn<ASFVCharacter>();
    const FText Hint = Prompt(S, Focus, Player && Player->IsFlashlightOn());
    GetTextSize(Hint.ToString(), W, H, Font, FontScale);
    const float X = S.IsOn() ? 366.f : 34.f;
    const bool bUrgent = S.GetPhase() == ESFVPhase::Silence || S.Remaining() > 0.f;
    Rect(X, -43, W / Scale + 36, 43, Background);
    Rect(X, -43, 3, 43, bUrgent ? Warm : Cold);
    Print(Hint, X + 18, -32, bUrgent ? Warm : Ink);
    if (Focus != ESFVPost::None)
    {
        DrawRect(Ink, Canvas->SizeX * .5f - 2 * Scale, Canvas->SizeY * .5f - 2 * Scale, 4 * Scale, 4 * Scale);
    }
    if (!S.IsOn()) return;

    Rect(34, -172, 312, 172, Background);
    Rect(34, -172, 312, 2, Cold);
    const int32 Freq = S.GetFrequency();
    Print(FText::Format(LOCTEXT("Frequency", "{0},{1} МГц"), FText::AsNumber(Freq / 10),
        FText::AsNumber(Freq % 10)), 51, -157, Cold);
    if (S.GetSource() != ESFVPost::None)
    {
        Print(S.GetSource() == ESFVPost::Intake ? LOCTEXT("Intake", "01") : LOCTEXT("Archive", "02"), 209, -157, Ink);
        Print(Bearing(Receiver->GetBearing()), 244, -157, Ink);
    }
    else Print(LOCTEXT("Scan", "поиск"), 244, -157, Dim);
    for (int32 I = S.MinFrequency; I <= S.MaxFrequency; ++I)
    {
        const bool bPeak = I == S.IntakeFrequency || I == S.ArchiveFrequency;
        const float Height = I == Freq ? 17 : (bPeak ? 12 : 5);
        Rect(51 + (I - S.MinFrequency) * 34, -115 - Height, 4, Height, I == Freq ? Warm : Dim);
    }
    const auto Row = [&](const FText& Label, float Y, ESFVRhythm Pattern, int32 Pulse)
    {
        Print(Label, 51, Y, Dim);
        if (Pattern == ESFVRhythm::Silence)
        {
            Rect(151, Y + 10, 168, 1, Dim);
            return;
        }
        for (int32 I = 0; I < 3; ++I)
        {
            const bool bLong = I == (Pattern == ESFVRhythm::ShortShortLong ? 2 : 0);
            Rect(151 + I * 60, Y + 6, bLong ? 48 : 16, 8, I == Pulse ? Warm : Cold);
        }
    };
    Row(LOCTEXT("Live", "ЭФИР"), -105, S.Live(), Receiver->GetPulse());
    Row(LOCTEXT("Saved", "ЗАПИСЬ"), -76, S.Recorded(), INDEX_NONE);
    Rect(51, -44, 276, 1, Dim);
    Print(LOCTEXT("Keys", "Колесо   Частота     ПКМ   Выкл."), 51, -32, Ink);
}

#undef LOCTEXT_NAMESPACE
