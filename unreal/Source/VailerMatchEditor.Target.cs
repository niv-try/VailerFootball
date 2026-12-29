using UnrealBuildTool;
public class VailerMatchEditorTarget : TargetRules
{
	public VailerMatchEditorTarget(TargetInfo Target) : base(Target)
	{
		Type = TargetType.Editor;
		DefaultBuildSettings = BuildSettingsVersion.Latest;
		IncludeOrderVersion = EngineIncludeOrderVersion.Latest;
		ExtraModuleNames.Add("VailerMatch");
	}
}
