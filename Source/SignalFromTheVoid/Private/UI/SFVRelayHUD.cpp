#include "SFVRelayHUD.h"

#include "AI/SFVWatchman.h"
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
    // Logical units preserve the edges of the viewport at wide and 4:3 aspect ratios.
    struct FSFVOverlay
    {
        AHUD& HUD;
        UFont* Font;
        float Scale, FontScale, Width, Height;

        float Measure(const FText& Text, float Size = 1.f) const
        {
            float W, H;
            HUD.GetTextSize(Text.ToString(), W, H, Font, FontScale * Size);
            return W / Scale;
        }

        void Rect(float X, float Y, float W, float H, FLinearColor Color) const
        {
            HUD.DrawRect(Color, X * Scale, Y * Scale, W * Scale, H * Scale);
        }

        void Print(const FText& Text, float X, float Y, FLinearColor Color = Ink, float Size = 1.f) const
        {
            HUD.DrawText(Text.ToString(), Color, X * Scale, Y * Scale, Font, FontScale * Size);
        }

        void Message(const FText& Text, float Y, FLinearColor Color = Ink) const
        {
            if (Text.IsEmpty()) return;
            const float W = Measure(Text);
            const float Size = FMath::Min(1.f, (Width - 96.f) / FMath::Max(1.f, W));
            const float X = (Width - W * Size) * .5f;
            Rect(X - 14, Y - 7, W * Size + 28, 34, Background);
            Print(Text, X, Y, Color, Size);
        }

        void Viewfinder(const ASFVCharacter& Player) const
        {
            // Only the camcorder has framing marks. Keep the sight line clear.
            const FLinearColor Frame(.82f, .98f, .88f, .62f);
            for (float X : {18.f, Width - 20.f})
            {
                for (float Y : {18.f, Height - 20.f})
                {
                    Rect(X, Y < 20.f ? Y : Y - 24.f, 2, 26, Frame);
                    Rect(X < 20.f ? X : X - 24.f, Y, 26, 2, Frame);
                }
            }
            const int32 Seconds = FMath::FloorToInt(Player.GetRecordingTime());
            const FText Clock = FText::AsCultureInvariant(FString::Printf(TEXT("%02d:%02d:%02d"),
                Seconds / 3600, (Seconds / 60) % 60, Seconds % 60));
            Rect(34, 30, 189, 35, Background);
            Rect(47, 42, 10, 10, FLinearColor(1.f, .042f, .018f, (Seconds % 2) ? .58f : 1.f));
            Print(LOCTEXT("Recording", "REC"), 66, 37);
            Rect(111, 39, 1, 17, Dim);
            Print(Clock, 125, 37);

            const float Charge = Player.GetBattery();
            const FLinearColor Display = Charge < .16f ? Warm : Ink;
            Rect(Width - 215, 30, 181, 35, Background);
            Print(Player.IsNightVisionOn() ? LOCTEXT("Infrared", "ИК") : LOCTEXT("Camera", "CAM"),
                Width - 202, 37, Player.IsNightVisionOn() ? Cold : Ink);
            Rect(Width - 156, 39, 1, 17, Dim);
            Print(FText::Format(LOCTEXT("Percentage", "{0}%"), FText::AsNumber(FMath::CeilToInt(Charge * 100.f))),
                Width - 144, 37, Display);
            Rect(Width - 91, 39, 40, 17, Display);
            Rect(Width - 51, 43, 3, 9, Display);
            Rect(Width - 89, 41, 36, 13, Background);
            if (Charge > 0.f) Rect(Width - 87, 43, 32.f * Charge, 9, Display);

            const float Zoom = Player.GetZoom();
            if (Zoom > .025f)
            {
                const float Mid = Height * .5f;
                Rect(Width - 58, Mid - 68, 1, 136, Frame);
                for (int32 I = 0; I <= 8; ++I)
                    Rect(Width - 58, Mid - 68 + I * 17, I % 4 ? 4 : 10, 1, Frame);
                Rect(Width - 67, Mid + 66 - Zoom * 136, 17, 4, Ink);
            }
        }

        void Help(bool bLure, bool bGraphics) const
        {
            const float X = (Width - 548.f) * .5f;
            const float Y = (Height - 466.f) * .5f;
            Rect(X, Y, 548, 466, Background);
            Rect(X, Y, 548, 2, Cold);
            Print(LOCTEXT("Controls", "Р-17    /    УПРАВЛЕНИЕ"), X + 26, Y + 23, Cold);
            Print(LOCTEXT("Release", "Отпустите TAB"), X + 403, Y + 25, Dim, .85f);
            Rect(X + 26, Y + 63, 496, 1, Dim);
            float Top = Y + 80;
            const auto Row = [&](const TCHAR* Keys, const FText& Action)
            {
                Print(FText::AsCultureInvariant(Keys), X + 26, Top, Cold);
                Print(Action, X + 202, Top);
                Top += 31;
            };
            Row(TEXT("WASD"), LOCTEXT("Move", "Движение"));
            Row(TEXT("SHIFT   /   CTRL"), LOCTEXT("Gait", "Бег   /   Тихий шаг"));
            Row(TEXT("F"), LOCTEXT("Flash", "Фонарь"));
            Row(TEXT("C   /   N"), LOCTEXT("Device", "Камера   /   Ночное видение"));
            Row(TEXT("ЛКМ"), LOCTEXT("Zoom", "Удерживать для приближения"));
            Row(TEXT("E   /   R"), LOCTEXT("ActionRecord", "Действие   /   Запись ритма"));
            Row(TEXT("ПКМ"), LOCTEXT("Decode", "Декодер"));
            Row(TEXT("Колесо   /   ↑ ↓"), LOCTEXT("Dial", "Частота"));
            if (bLure) Row(TEXT("Q"), LOCTEXT("Lure", "Бросить приманку в точку прицела"));
            Row(TEXT("F5   /   F9"), LOCTEXT("SaveLoad", "Сохранить   /   Загрузить"));
            if (bGraphics) Row(TEXT("F6   /   F7   /   F8"), LOCTEXT("Profiles", "Графика   /   Принять   /   Отменить"));
            Print(LOCTEXT("BatteryHelp", "Заряд восстанавливается, пока ночное видение выключено."),
                X + 26, Y + 428, Dim, .88f);
        }
    };
}

void ASFVRelayHUD::DrawHUD()
{
    Super::DrawHUD();
    using namespace SFVDisplay;
    if (!Canvas || !PlayerOwner || !GEngine) return;
    const float Scale = FMath::Min(Canvas->SizeX / 1280.f, Canvas->SizeY / 720.f);
    UFont* Font = GEngine->GetLargeFont();
    if (!Font || Scale <= 0.f) return;
    float W, H;
    GetTextSize(TEXT("Рм"), W, H, Font);
    const float FontScale = 20.f * Scale / FMath::Max(H, 1.f);
    const FSFVOverlay UI{*this, Font, Scale, FontScale, Canvas->SizeX / Scale, Canvas->SizeY / Scale};
    const auto* Player = PlayerOwner->GetPawn<ASFVCharacter>();
    const auto* Controller = Cast<ASFVPlayerController>(PlayerOwner);
    const auto* Point = Controller ? Controller->GetFocusedPoint() : nullptr;
    const auto* Guard = ASFVWatchman::Find(GetWorld());
    const auto* Receiver = PlayerOwner->FindComponentByClass<USFVReceiverComponent>();
    const bool bCamera = Player && Player->IsCamcorderRaised();
    if (PlayerOwner->IsInputKeyDown(EKeys::Tab))
    {
        UI.Help(Guard != nullptr, GetWorld()->WorldType == EWorldType::Game);
        return;
    }
    if (bCamera) UI.Viewfinder(*Player);
    if (Controller) UI.Message(Controller->CurrentNotice(), bCamera ? 86.f : 37.f);
    UI.Message(GetWorld()->GetSubsystem<USFVAudioSubsystem>()->CurrentCaption(), UI.Height - 245.f);
    if (Guard) UI.Message(Guard->Threat(), UI.Height - 286.f, Warm);
    if (Player && Player->GetStamina() < .99f)
    {
        UI.Rect(UI.Width * .5f - 84, UI.Height - 96, 168, 3, Background);
        UI.Rect(UI.Width * .5f - 84, UI.Height - 96, 168 * Player->GetStamina(), 3,
            Player->GetStamina() < .35f ? Warm : Cold);
    }
    if (Point)
    {
        UI.Rect(UI.Width * .5f - 2, UI.Height * .5f - 2, 4, 4, Ink);
        if (!Point->Prompt.IsEmpty() && (!Receiver || !Receiver->IsReady()))
            UI.Message(FText::Format(LOCTEXT("UsePoint", "E    {0}"), Point->Prompt), UI.Height - 63.f);
    }
    if (!Receiver || !Receiver->IsReady()) return;
    const auto& S = Receiver->GetSession();
    if (!bCamera && S.GetPhase() == ESFVPhase::Seal && !Point && !S.IsOn() && Player && Player->GetStamina() >= .99f)
    {
        const FText Keys = LOCTEXT("Intro", "F   Фонарь      C   Камера      N   Ночное видение      TAB   Помощь");
        UI.Rect(34, UI.Height - 112, UI.Measure(Keys, .9f) + 36, 33, Background);
        UI.Print(Keys, 52, UI.Height - 105, Ink, .9f);
    }
    if (Guard && S.GetPhase() != ESFVPhase::Complete)
    {
        const float Time = Guard->LureCooldown();
        const FText Lure = Time > 0.f ? FText::Format(LOCTEXT("LureWait", "Q    {0} с"),
            FText::AsNumber(FMath::CeilToInt(Time))) : LOCTEXT("LureReady", "Q    Приманка");
        const float Left = UI.Width - UI.Measure(Lure, .88f) - 58.f;
        UI.Rect(Left, UI.Height - 112, UI.Width - Left - 34.f, 33, Background);
        UI.Print(Lure, Left + 12, UI.Height - 105, Time > 0.f ? Dim : Ink, .88f);
    }

    const ESFVPost Focus = Receiver->DisplayFocus();
    const bool bUrgent = S.GetPhase() == ESFVPhase::Silence || S.Remaining() > 0.f;
    FText Hint = Guard && !bUrgent && S.ActionAt(Focus) == ESFVAction::None ? Guard->Objective() : FText::GetEmpty();
    if (Point && !Point->Prompt.IsEmpty() && !bUrgent)
        Hint = FText::Format(LOCTEXT("UsePoint", "E    {0}"), Point->Prompt);
    if (Hint.IsEmpty()) Hint = Prompt(S, Focus, Player && Player->IsFlashlightOn());
    const float Left = S.IsOn() ? 366.f : 34.f;
    const float TextWidth = UI.Measure(Hint);
    const float Shrink = FMath::Min(1.f, (UI.Width - Left - 70.f) / FMath::Max(1.f, TextWidth));
    UI.Rect(Left, UI.Height - 73, TextWidth * Shrink + 36, 43, Background);
    UI.Rect(Left, UI.Height - 73, 3, 43, bUrgent ? Warm : Cold);
    UI.Print(Hint, Left + 18, UI.Height - 62, bUrgent ? Warm : Ink, Shrink);
    if (!S.IsOn()) return;

    const auto Rect = [&](float X, float Y, float Width, float Height, const FLinearColor& Color)
    {
        UI.Rect(X, UI.Height - 30 + Y, Width, Height, Color);
    };
    const auto Print = [&](const FText& Text, float X, float Y, const FLinearColor& Color)
    {
        UI.Print(Text, X, UI.Height - 30 + Y, Color);
    };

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
