#include "VFLink.h"
#include "HAL/RunnableThread.h"
#include "HAL/PlatformProcess.h"
#include "Interfaces/IPv4/IPv4Address.h"
#include "Interfaces/IPv4/IPv4Endpoint.h"
#include "Sockets.h"
#include "SocketSubsystem.h"

FVFLink::FVFLink(int32 InPort, const FString& InToken) : Port(InPort), Token(InToken)
{
	Thread = FRunnableThread::Create(this, TEXT("VFLink"), 0, TPri_AboveNormal);
}

FVFLink::~FVFLink()
{
	bStop = true;
	if (Thread)
	{
		Thread->Kill(true);
		delete Thread;
	}
}

bool FVFLink::Flush(FSocket* S)
{
	FString Json;
	while (Outgoing.Dequeue(Json))
	{
		const FTCHARToUTF8 Utf8(*Json);
		TArray<uint8> B;
		const uint32 N = Utf8.Length();
		B.Append(reinterpret_cast<const uint8*>(&N), 4);
		B.Append(reinterpret_cast<const uint8*>(Utf8.Get()), N);
		int32 Done = 0;
		while (Done < B.Num())
		{
			int32 Sent = 0;
			if (!S->Send(B.GetData() + Done, B.Num() - Done, Sent) || Sent <= 0)
			{
				return false;
			}
			Done += Sent;
		}
	}
	return true;
}

bool FVFLink::Read(FSocket* S, uint8* Dst, int32 Num)
{
	int32 Done = 0;
	while (Done < Num)
	{
		if (bStop)
		{
			return false;
		}
		if (!S->Wait(ESocketWaitConditions::WaitForRead, FTimespan::FromMilliseconds(20)))
		{
			if (!Flush(S) || S->GetConnectionState() == SCS_ConnectionError)
			{
				return false;
			}
			continue;
		}
		int32 Got = 0;
		if (!S->Recv(Dst + Done, Num - Done, Got) || Got <= 0)
		{
			return false;
		}
		Done += Got;
	}
	return true;
}

uint32 FVFLink::Run()
{
	ISocketSubsystem* Sub = ISocketSubsystem::Get(PLATFORM_SOCKETSUBSYSTEM);
	while (!bStop)
	{
		FSocket* S = Sub->CreateSocket(NAME_Stream, TEXT("VFLink"), false);
		const TSharedRef<FInternetAddr> Addr = FIPv4Endpoint(FIPv4Address(127, 0, 0, 1), static_cast<uint16>(Port)).ToInternetAddr();
		if (S && S->Connect(*Addr))
		{
			S->SetNoDelay(true);
			int32 Size = 0;
			S->SetReceiveBufferSize(4 << 20, Size);
			FString Stale;
			while (Outgoing.Dequeue(Stale)) {}
			Outgoing.Enqueue(FString::Printf(TEXT("{\"k\":\"hello\",\"t\":\"%s\"}"), *Token));
			bUp = Flush(S);
			while (bUp && !bStop)
			{
				uint32 N = 0;
				if (!Read(S, reinterpret_cast<uint8*>(&N), 4) || N == 0 || N > (1u << 28))
				{
					break;
				}
				TArray<uint8> Body;
				Body.SetNumUninitialized(N);
				if (!Read(S, Body.GetData(), N))
				{
					break;
				}
				In.Enqueue(MoveTemp(Body));
				if (!Flush(S))
				{
					break;
				}
			}
			bUp = false;
		}
		if (S)
		{
			S->Close();
			Sub->DestroySocket(S);
		}
		if (!bStop)
		{
			FPlatformProcess::Sleep(0.5f);
		}
	}
	return 0;
}
