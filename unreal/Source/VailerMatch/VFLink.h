#pragma once
#include "CoreMinimal.h"
#include "HAL/Runnable.h"
#include "HAL/ThreadSafeBool.h"
#include "Containers/Queue.h"

class FSocket;
class FRunnableThread;

/** Local TCP connection to the game. Every message is a uint32 length followed by the body. */
class FVFLink : public FRunnable
{
public:
	FVFLink(int32 InPort, const FString& InToken);
	virtual ~FVFLink() override;

	virtual uint32 Run() override;
	virtual void Stop() override { bStop = true; }

	bool Pop(TArray<uint8>& Out) { return In.Dequeue(Out); }
	void Send(const FString& Json) { Outgoing.Enqueue(Json); }
	bool IsUp() const { return bUp; }

private:
	bool Read(FSocket* S, uint8* Dst, int32 Num);
	bool Flush(FSocket* S);

	int32 Port;
	FString Token;
	FThreadSafeBool bStop = false;
	FThreadSafeBool bUp = false;
	TQueue<TArray<uint8>, EQueueMode::Spsc> In;
	TQueue<FString, EQueueMode::Mpsc> Outgoing;
	FRunnableThread* Thread = nullptr;
};
