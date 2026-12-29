using UnrealBuildTool;
public class VailerMatchTarget : TargetRules
{
	public VailerMatchTarget(TargetInfo Target) : base(Target)
	{
		Type = TargetType.Game;
		DefaultBuildSettings = BuildSettingsVersion.Latest;
		IncludeOrderVersion = EngineIncludeOrderVersion.Latest;
		ExtraModuleNames.Add("VailerMatch");
	}
}
