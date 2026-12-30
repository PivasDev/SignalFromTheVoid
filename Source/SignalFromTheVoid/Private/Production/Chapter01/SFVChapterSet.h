#pragma once

#include "CoreMinimal.h"

class ASFVControl;
class ASFVDoor;
class ASFVPowerPanel;
class USFVUsePoint;
class UMaterialInterface;
class UMaterialInstanceDynamic;
class UStaticMesh;
class UStaticMeshComponent;
class UPointLightComponent;

// Construction helpers for the disposable walk. Units are centimetres, dimensions are full size.
struct FSFVChapterSet
{
    FSFVChapterSet(UWorld* World, UStaticMesh* Shape, UMaterialInterface* Base);

    static inline const FLinearColor Plaster{.52f,.54f,.46f};
    static inline const FLinearColor Paint{.09f,.18f,.155f};
    static inline const FLinearColor Steel{.24f,.27f,.26f};
    static inline const FLinearColor Ink{.028f,.039f,.044f};
    static inline const FLinearColor Ochre{.92f,.40f,.07f};
    static inline const FLinearColor Paper{.90f,.83f,.65f};
    static inline const FLinearColor Red{.37f,.049f,.026f};

    void Finish(UStaticMeshComponent* Mesh, FVector Size, FLinearColor Color);
    UStaticMeshComponent* Box(FVector At, FVector Size, FLinearColor Color, bool bSolid = false,
        USceneComponent* Parent = nullptr);
    UPointLightComponent* Lamp(FVector At, FLinearColor Color, float Intensity, float Radius = 560.f);
    void Sign(const FText& Text, FVector At, double Yaw, float Height);
    void Portal(double X, double YMin, double YMax, double Y = 0.);
    void CrossWall(double Y, double Start, double End, double Opening, const FText& Number);
    void Door(ASFVDoor& Gate);
    void Feeder(ASFVPowerPanel& Panel, TArray<TObjectPtr<UStaticMeshComponent>>& Switches);
    void Arrival();
    void Service();
    void Housing();
    void Button(ASFVControl& Control, FVector At, bool bDevice = false);
    void Pass(ASFVControl& Control);
    void LineSelector(USFVUsePoint& Selector, TObjectPtr<UStaticMeshComponent>& Desk, TObjectPtr<UStaticMeshComponent>& Speaker);

private:
    AActor* Shell;
    USceneComponent* Root;
    UStaticMesh* Cube;
    UMaterialInterface* Surface;
    TMap<FLinearColor, UMaterialInstanceDynamic*> Materials;
};
