#include "SFVChapterMode.h"

#include "SFVChapterPickup.h"
#include "Engine/Canvas.h"
#include "Engine/Engine.h"
#include "Engine/World.h"
#include "GameFramework/PlayerController.h"
#include "Kismet/GameplayStatics.h"

#define LOCTEXT_NAMESPACE "SFVChapter"

void ASFVChapterHUD::DrawDocuments(float S, int32 Serial, bool bReport, bool bSigned)
{
    const float X = Canvas->SizeX * .5f - (bReport ? 363.f : 168.f) * S;
    const float Y = Canvas->SizeY * .5f - 111.f * S;
    const FLinearColor Paper(.86f,.8f,.62f), Ink(.018f,.033f,.034f), Paint(.036f,.14f,.13f), Rust(.49f,.086f,.027f);
    const auto Rect = [this, S, X, Y](float Left, float Top, float W, float H, FLinearColor Fill)
    {
        DrawRect(Fill, X+Left*S,Y+Top*S,W*S,H*S);
    };
    const auto Text = [this, S, X, Y](const FText& Message, float Left, float Top, FLinearColor Tint, float Size=1.f)
    {
        DrawText(Message.ToString(), Tint, X+Left*S,Y+Top*S,GEngine->GetMediumFont(),Size*S);
    };
    const FText Number = FText::AsNumber(Serial);
    DrawRect(FLinearColor(0,0,0,.55f),0,0,Canvas->SizeX,Canvas->SizeY);
    Rect(0,0,310,24,Paper);
    Rect(0,24,336,188,Paper);
    Rect(0,30,336,35,Paint);
    Text(LOCTEXT("Badge","ТЕХНИЧЕСКАЯ СЛУЖБА"),17,38,Paper);
    Rect(20,81,55,58,Paint);
    Rect(31,90,33,23,Paper);
    Rect(44,113,6,18,Paper);
    Text(LOCTEXT("Id","ЛИЧНЫЙ ПРОПУСК"),94,83,Ink);
    Text(Number,94,103,Ink,1.4f);
    for (int32 I=0; I<43; ++I)
        Rect(20+I*5,160,1+(I*I+I/3)%4,27,Ink);
    Rect(250,160,85,27,Rust);
    Text(LOCTEXT("Chipped","Скол на верхнем крае"),0,228,Paper);
    if (!bReport) return;
    Rect(378,-19,348,251,Paper);
    for (int32 I=0; I<29; ++I)
        for (float Edge : {-21.f,229.f}) Rect(381+12*I,Edge,7,6,Ink);
    Text(LOCTEXT("Slip","КОРЕШОК   /   РАПОРТ 214"),396,4,Ink);
    Rect(396,35,308,2,Ink);
    Text(FText::Format(LOCTEXT("Registry","ПРОПУСК   {0}"), Number),396,52,Ink);
    Text(LOCTEXT("Returned","СДАН   /   ЯЧЕЙКА 214"),396,82,Ink);
    Text(LOCTEXT("Gone","ТЕХНИК ВЫБЫЛ"),396,117,Rust,1.16f);
    Rect(396,157,308,1,Ink);
    Text(bSigned ? LOCTEXT("Approval","РАСХОЖДЕНИЕ ЗАВЕРЕНО") : LOCTEXT("Pending","ПОДПИСЬ   ___________"),396,177,Paint);
}

void ASFVChapterHUD::DrawHUD()
{
    Super::DrawHUD();
    const auto* Chapter = GetWorld()->GetAuthGameMode<ASFVChapterMode>();
    if (!Canvas || !Chapter || UGameplayStatics::IsGamePaused(this)) return;
    const float S = FMath::Clamp(FMath::Min(Canvas->SizeX/1280.f, Canvas->SizeY/720.f), .65f, 2.5f);
    const FLinearColor Light(.92f,.92f,.83f), Amber(1.f,.63f,.19f), Dark(.009f,.019f,.019f,.90f);
    auto* Font = GEngine->GetMediumFont();
    if (Chapter->IsFinished())
    {
        DrawRect(FLinearColor(.004f,.012f,.014f,1.f), 0,0,Canvas->SizeX,Canvas->SizeY);
        const auto Center = [this, S, Font](const FText& Text, float Line, float Size, FLinearColor Ink)
        {
            float W, H;
            GetTextSize(Text.ToString(), W, H, Font, S*Size);
            DrawText(Text.ToString(), Ink, (Canvas->SizeX-W)*.5f, (Canvas->SizeY-H)*.5f+Line*S, Font, S*Size);
        };
        Center(LOCTEXT("Confirmed","ЗАЯВКА 214     /     ВЫХОД ПОДТВЕРЖДЁН"), -87, 1.15f, Amber);
        Center(LOCTEXT("Title","SIGNAL FROM THE VOID"), -15, 2.8f, Light);
        Center(LOCTEXT("Done","Спуск     /     Конец демоверсии"), 46, 1.15f, Light);
        Center(LOCTEXT("Restart","Enter     Начать заново"), 151, 1.f, Amber);
        return;
    }
    const auto Line = [this, S, Font, Dark](const FText& Text, float Y, FLinearColor Color)
    {
        const FString Message = Text.ToString();
        float W, H;
        GetTextSize(Message, W, H, Font, S);
        DrawRect(Dark, 24*S, Y - 6*S, W + 24*S, H + 12*S);
        DrawText(Message, Color, 36*S, Y, Font, S);
    };
    Line(LOCTEXT("Order", "01    /    СПУСК       ЗАЯВКА 214"), 30*S, Amber);
    Line(Chapter->Objective(), 62*S, Light);
    const auto* Pass = Cast<ASFVChapterPickup>(Chapter->FindControl(SFVChapter::Card));
    const bool bCard = Pass && Pass->IsCarried();
    if (bCard && PlayerOwner && PlayerOwner->IsInputKeyDown(EKeys::I))
    {
        DrawDocuments(S, Pass->GetSerial(), Chapter->FindControl(SFVChapter::Reader)->IsActive(),
            Chapter->FindControl(SFVChapter::Staff)->IsActive());
        Line(LOCTEXT("Release", "Отпустите I, чтобы убрать документы"), Canvas->SizeY-62*S, Amber);
        return;
    }
    if (Chapter->IsAnswering())
        Line(LOCTEXT("Dispatch", "Переговорник     «Квартира 214. Заявитель отмечен как выбывший»"), Canvas->SizeY-108*S, Amber);
    Line(bCard ? LOCTEXT("Docs", "WASD   Шаг      E   Действие      I   Документы      P   Пауза")
        : LOCTEXT("Keys", "WASD   Шаг      E   Действие      P   Пауза"), Canvas->SizeY-62*S, Light);
}

#undef LOCTEXT_NAMESPACE
