#include "Modules/ModuleManager.h"
#include "Misc/CommandLine.h"
#include "Misc/Parse.h"
#if PLATFORM_WINDOWS
#include "Windows/AllowWindowsPlatformTypes.h"
#include <windows.h>
#include <dwmapi.h>
#include "Windows/HideWindowsPlatformTypes.h"
#pragma comment(lib, "dwmapi.lib")

// Under the game's page (-VFOverlay) the engine would first show a framed window with a taskbar button on top of the page and take the
// keyboard, ten seconds before the page says where the window belongs. So the window is made plain and invisible ("cloaked") just before
// Windows shows it, and it is never activated. AVFDirector::Window() puts it under the page and makes it visible.
namespace
{
	HHOOK ShowHook = nullptr, ActHook = nullptr;

	LRESULT CALLBACK OnShow(int Code, WPARAM W, LPARAM L)
	{
		const CWPSTRUCT* M = reinterpret_cast<const CWPSTRUCT*>(L);
		if (Code == HC_ACTION && M->message == WM_WINDOWPOSCHANGING)
		{
			WINDOWPOS* P = reinterpret_cast<WINDOWPOS*>(M->lParam);
			TCHAR Name[64] = {};
			if ((P->flags & SWP_SHOWWINDOW) && !GetPropW(M->hwnd, TEXT("VFSeen")) && GetClassNameW(M->hwnd, Name, 64) && FCString::Strcmp(Name, TEXT("UnrealWindow")) == 0)
			{
				SetPropW(M->hwnd, TEXT("VFSeen"), reinterpret_cast<HANDLE>(1));
				const BOOL Hide = 1;
				DwmSetWindowAttribute(M->hwnd, DWMWA_CLOAK, &Hide, sizeof(Hide));
				SetWindowLongPtr(M->hwnd, GWL_EXSTYLE, (GetWindowLongPtr(M->hwnd, GWL_EXSTYLE) & ~static_cast<LONG_PTR>(WS_EX_APPWINDOW)) | WS_EX_NOACTIVATE | WS_EX_TOOLWINDOW);
			}
		}
		return CallNextHookEx(ShowHook, Code, W, L);
	}

	LRESULT CALLBACK OnActivate(int Code, WPARAM W, LPARAM L)
	{
		return Code == HCBT_ACTIVATE || Code == HCBT_SETFOCUS ? 1 : CallNextHookEx(ActHook, Code, W, L);
	}
}
#endif

// The engine's debugging part (Trace) listens on port 1985 on every network, and Windows Firewall then asks the player about it on top of the
// first match. The installed engine has no switch for it. So whatever this program would open to every network is opened to this computer only:
// the address of Winsock's bind() in the import table is replaced before the engine starts. The game itself only connects to 127.0.0.1.
#if PLATFORM_WINDOWS && !WITH_EDITOR && IS_MONOLITHIC
namespace
{
	using FBind = int(WINAPI*)(UPTRINT, const void*, int);
	FBind RealBind = nullptr;

	int WINAPI LocalBind(UPTRINT Socket, const void* Address, int Size)
	{
		struct { uint16 Family, Port; uint32 Ip; uint8 Rest[8]; } In = {};
		if (Address && Size == sizeof(In))
		{
			memcpy(&In, Address, sizeof(In));
			if (In.Family == 2 && In.Ip == 0) // IPv4, every network
			{
				In.Ip = 0x0100007F; // 127.0.0.1
				return RealBind(Socket, &In, Size);
			}
		}
		return RealBind(Socket, Address, Size);
	}

	struct FLocalOnly
	{
		FLocalOnly()
		{
			const HMODULE Lib = GetModuleHandleW(L"ws2_32.dll");
			void* const Real = Lib ? reinterpret_cast<void*>(GetProcAddress(Lib, "bind")) : nullptr;
			uint8* Base = reinterpret_cast<uint8*>(GetModuleHandleW(nullptr));
			if (!Real || !Base) { return; }
			const IMAGE_NT_HEADERS* Nt = reinterpret_cast<const IMAGE_NT_HEADERS*>(Base + reinterpret_cast<const IMAGE_DOS_HEADER*>(Base)->e_lfanew);
			const IMAGE_DATA_DIRECTORY& Dir = Nt->OptionalHeader.DataDirectory[IMAGE_DIRECTORY_ENTRY_IMPORT];
			if (!Dir.VirtualAddress) { return; }
			RealBind = reinterpret_cast<FBind>(Real);
			for (const IMAGE_IMPORT_DESCRIPTOR* D = reinterpret_cast<const IMAGE_IMPORT_DESCRIPTOR*>(Base + Dir.VirtualAddress); D->Name; ++D)
			{
				if (_stricmp(reinterpret_cast<const char*>(Base + D->Name), "ws2_32.dll") != 0) { continue; }
				for (void** T = reinterpret_cast<void**>(Base + D->FirstThunk); *T; ++T)
				{
					DWORD Old = 0;
					if (*T == Real && VirtualProtect(T, sizeof(void*), PAGE_READWRITE, &Old))
					{
						*T = reinterpret_cast<void*>(&LocalBind);
						VirtualProtect(T, sizeof(void*), Old, &Old);
					}
				}
			}
		}
	} LocalOnly;
}
#endif
class FVailerMatchModule : public FDefaultGameModuleImpl
{
public:
	virtual void StartupModule() override
	{
#if PLATFORM_WINDOWS
		if (!GIsEditor && FParse::Param(FCommandLine::Get(), TEXT("VFOverlay")))
		{
			ShowHook = SetWindowsHookExW(WH_CALLWNDPROC, OnShow, nullptr, GetCurrentThreadId());
			ActHook = SetWindowsHookExW(WH_CBT, OnActivate, nullptr, GetCurrentThreadId());
		}
#endif
	}
	virtual void ShutdownModule() override
	{
#if PLATFORM_WINDOWS
		if (ShowHook) { UnhookWindowsHookEx(ShowHook); ShowHook = nullptr; }
		if (ActHook) { UnhookWindowsHookEx(ActHook); ActHook = nullptr; }
#endif
	}
};
IMPLEMENT_PRIMARY_GAME_MODULE(FVailerMatchModule, VailerMatch, "VailerMatch");
