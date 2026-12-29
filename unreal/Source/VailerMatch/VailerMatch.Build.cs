using UnrealBuildTool;
public class VailerMatch : ModuleRules
{
	public VailerMatch(ReadOnlyTargetRules Target) : base(Target)
	{
		PCHUsage = PCHUsageMode.UseExplicitOrSharedPCHs;
		PublicDependencyModuleNames.AddRange(new string[] { "Core", "CoreUObject", "Engine", "InputCore" });
		PrivateDependencyModuleNames.AddRange(new string[] { "Sockets", "Networking", "Json", "ImageWrapper", "ImageCore", "MeshDescription", "StaticMeshDescription", "RenderCore", "RHI", "Slate", "SlateCore", "ApplicationCore" });
	}
}
