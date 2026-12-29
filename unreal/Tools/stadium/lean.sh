# pictures of the whole match while somebody plays on this computer: lean.sh TAG VIEWS [RECS]. Loads only what they need, about 2.7 GB
cd "/c/Users/liamm/Documents/Unreal Projects/VailerMatch"
export XTRA="-dpcvars=r.PSOPrecaching=0,r.PSOPrecache.GlobalShaders=0,r.PSOPrecache.Components=0,r.Streaming.PoolSize=350,r.SkinCache.SceneMemoryLimitInMB=64" RES="${RES:--ResX=1280 -ResY=720}" LITE=1 LEAN=1 SETTLE=${SETTLE:-6000}
bash Tools/stadium/go.sh $1 ${3:-day-who} $2 ${MAX:-100}
