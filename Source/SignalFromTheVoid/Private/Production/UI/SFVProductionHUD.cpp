#include "SFVProductionHUD.h"

#include "Audio/SFVAudioSubsystem.h"
#include "Engine/Canvas.h"
#include "Engine/Engine.h"
#include "Engine/World.h"
#include "Production/Player/SFVExplorer.h"
#include "Production/Player/SFVOperator.h"
#include "Production/SFVProductionMode.h"

#define LOCTEXT_NAMESPACE "SFVProductionHUD"

void ASFVProductionHUD::DrawHUD()
{
    Super::DrawHUD();
    const auto* PC = Cast<ASFVOperator>(PlayerOwner);
    const auto* Run = GetWorld()->GetGameState<ASFVRunState>();
    if (!Canvas || !PC || !Run) return;

    const float S = FMath::Clamp(FMath::Min(Canvas->SizeX / 1280.f, Canvas->SizeY / 720.f), .65f, 2.5f);
    const float X = Canvas->SizeX * .5f, Y = Canvas->SizeY * .5f;
    const FLinearColor Ink(.88f, .95f, .91f), Amber(1.f, .65f, .22f), Plate(.008f, .016f, .02f, .88f);
    auto* Font = GEngine->GetMediumFont();
    const auto Label = [this, X, S, Font, Plate](const FText& Text, float Line, const FLinearColor& Color)
    {
        if (Text.IsEmpty()) return;
        float Width, Height;
        const FString Message = Text.ToString();
        GetTextSize(Message, Width, Height, Font, S);
        DrawRect(Plate, X - Width * .5f - 14 * S, Line - 7 * S, Width + 28 * S, Height + 14 * S);
        DrawText(Message, Color, X - Width * .5f, Line, Font, S);
    };
    if (Run->Phase == ESFVRunPhase::Paused)
    {
        DrawRect(FLinearColor(0, 0, 0, .56f), 0, 0, Canvas->SizeX, Canvas->SizeY);
        Label(LOCTEXT("Pause", "Пауза     /     P    Продолжить"), Y, Ink);
        return;
    }

    DrawRect(Plate, X - 3*S, Y - 3*S, 6*S, 6*S);
    DrawRect(Ink, X - 1.5f*S, Y - 1.5f*S, 3*S, 3*S);
    const float PromptY = Y + 214*S;
    Label(PC->Prompt(), PromptY, Ink);
    Label(PC->Notice(), Y - 180*S, Amber);
    Label(GetWorld()->GetSubsystem<USFVAudioSubsystem>()->CurrentCaption(), 2*Y - 98*S, Ink);
    if (const float Progress = PC->HoldFraction(); Progress > 0.f)
    {
        const float ProgressY = PromptY + 28*S;
        DrawRect(Plate, X - 95*S, ProgressY, 190*S, 4*S);
        DrawRect(Amber, X - 95*S, ProgressY, Progress * 190*S, 4*S);
    }
    if (const auto* Player = PC->GetPawn<ASFVExplorer>(); Player && Player->GetStamina() < .999f)
    {
        DrawRect(Plate, 32*S, 2*Y - 30*S, 130*S, 4*S);
        DrawRect(Player->IsExhausted() ? Amber : Ink, 32*S, 2*Y - 30*S, Player->GetStamina() * 130*S, 4*S);
    }
}

#undef LOCTEXT_NAMESPACE
