using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using Kingmaker;
using Kingmaker.View;
using Kingmaker.Localization;
using Kingmaker.Localization.Shared;
using Kingmaker.Blueprints.Root;
using Kingmaker.UI;
using Kingmaker.UI.MVVM;
using Kingmaker.UI.MVVM._PCView.ServiceWindows.LocalMap;
using Kingmaker.UI.MVVM._VM.ServiceWindows;
using Kingmaker.EntitySystem.Entities;
using Newtonsoft.Json.Linq;
using UnityEngine;

namespace PathfinderToolkit;

internal static partial class Control
{
    static float Number(JToken value,float min=-360,float max=360)
    {
        if (value?.Type==JTokenType.Integer || value?.Type==JTokenType.Float) {
            var x=(float)value;
            if (x>=min && x<=max) return x;
        }
        throw new ArgumentException("invalid_number");
    }

    static System.Collections.Generic.IEnumerable<UnitEntityData> Actors() =>
        Game.Instance.LoadedAreaState.AllEntityData.OfType<UnitEntityData>().Concat(Game.Instance.Player.Party)
            .Concat(Game.Instance.Player.RemoteCompanions)
            .Distinct().Where(u=>u.IsInGame && !u.DestroyMark && u.View!=null);

    static object Units()
    {
        var rows=Actors().Take(513).Select(u=>new {instance=u.UniqueId,name=u.CharacterName,
            guid=u.OriginalBlueprint.AssetGuid.ToString(),x=u.Position.x,y=u.Position.y,z=u.Position.z}).ToArray();
        var doors=ClosedDoors().Take(64).Select(o=>new {instance=o.UniqueId,x=o.Position.x,y=o.Position.y,z=o.Position.z}).ToArray();
        return new {hero=Game.Instance.Player.MainCharacter.Value.UniqueId,units=rows.Take(512),truncated=rows.Length>512,closedDoors=doors};
    }

    static UnitEntityData Unit(JObject args)
    {
        var id=(string)args["instance"];
        var target=Actors().SingleOrDefault(u=>u.UniqueId==id);
        if (string.IsNullOrEmpty(id) || target?.View==null || !target.IsInGame || target.DestroyMark)
            throw new ArgumentException("target_missing");
        return target;
    }

    sealed class View
    {
        readonly CameraRig rig;
        readonly Vector3 position;
        readonly float yaw,zoom,fov;
        public View(CameraRig camera)
        {
            rig=camera;
            position=rig.transform.position;
            yaw=rig.transform.eulerAngles.y;
            zoom=rig.CameraZoom.CurrentNormalizePosition;
            fov=rig.Camera.fieldOfView;
        }
        public void Restore()
        {
            if (!rig || !ReferenceEquals(Game.Instance.LoadedAreaState,scene) || Game.Instance.UI.GetCameraRig()!=rig)
                throw new InvalidOperationException("camera_changed");
            rig.ScrollToImmediately(position);
            rig.RotateToImmediately(yaw);
            rig.CameraZoom.ZoomToImmediate(zoom);
            if (Game.Instance.CurrentlyLoadedArea.IsGlobalMap) rig.Camera.fieldOfView=fov;
        }
    }

    static View baseline;
    static object CameraInfo()
    {
        var rig=Game.Instance.UI?.GetCameraRig();
        if (!rig || !rig.CameraZoom) return null;
        var p=rig.transform.position;
        var layout=Game.Instance.CurrentlyLoadedArea?.IsGlobalMap==true
            ? AppDomain.CurrentDomain.GetData("PathfinderToolkit.WotR.MapPins.v1") as Tuple<int,Dictionary<string,Rect>> : null;
        var pins=layout!=null && layout.Item1>=Time.frameCount-1 ? layout.Item2.Take(48).Select(pair=>new {
            id=pair.Key, pair.Value.xMin, pair.Value.yMin, pair.Value.xMax, pair.Value.yMax
        }).ToArray() : null;
        return new {x=p.x,y=p.y,z=p.z,angle=rig.transform.eulerAngles.y,distance=1-rig.CameraZoom.CurrentNormalizePosition,
            fov=rig.Camera.fieldOfView,width=Screen.width,height=Screen.height,pins};
    }

    static void InspectMap(ActionState job)
    {
        var game=Game.Instance;
        var ui=RootUIContext.Instance.InGameVM;
        var windows=ui?.StaticPartVM?.ServiceWindowsVM;
        if (mode!="lab" || game.CurrentlyLoadedArea.IsGlobalMap || game.IsFullScreenUI ||
            windows?.CurrentWindow!=ServiceWindowsType.None || windows.LocalMapVM.Value!=null)
            throw new InvalidOperationException("map_unavailable");
        var file=Path.Combine(Folder,job.Id+"-map.png");
        var start=Time.realtimeSinceStartup;
        var limit=start+14;
        var frame=Time.frameCount;
        bool captured=false,opened=false,closing=false;
        uint played=0;
        var audio=BlueprintRoot.Instance.UIRoot.BlueprintUISound.GetSound(UISoundType.MapOpen)?.Id;
        var eventId=string.IsNullOrEmpty(audio) ? 0u : AkSoundEngine.GetIDFromString(audio);
        var playing=new uint[64];
        object result=null;
        void Close() {
            if (ReferenceEquals(ui,RootUIContext.Instance.InGameVM) && windows.CurrentWindow==ServiceWindowsType.LocalMap)
                windows.HandleCloseAll();
        }
        job.LongAction=true;
        Begin(job,()=>{
            if (game.IsLoadingSave || !ReferenceEquals(scene,game.LoadedAreaState) || !ReferenceEquals(ui,RootUIContext.Instance.InGameVM) ||
                game.Player.IsInCombat || game.DialogController.Dialog!=null || Time.realtimeSinceStartup>limit)
                throw new InvalidOperationException("map_interrupted");
            if (closing) {
                if (windows.CurrentWindow!=ServiceWindowsType.None || game.IsFullScreenUI || game.IsPaused) return false;
                job.Finish("ok",result);
                return true;
            }
            var map=windows.LocalMapVM.Value;
            if (map==null) {
                if (opened || Time.frameCount-frame>60) throw new InvalidOperationException("map_not_open");
                return false;
            }
            opened=true;
            if (played==0 && eventId!=0 && game.UI.Common && AkSoundEngine.IsInitialized()) {
                uint count=(uint)playing.Length;
                AkSoundEngine.GetPlayingIDsFromGameObject(game.UI.Common.gameObject,ref count,playing);
                played=playing.Take((int)Math.Min(count,(uint)playing.Length))
                    .FirstOrDefault(id=>id!=0 && AkSoundEngine.GetEventIDFromPlayingID(id)==eventId);
            }
            var draw=map.DrawResult.Value;
            // LocalMapVM creates the render texture before the parchment opening animation settles.
            if (draw.Canceled || !draw.ColorRT || !draw.DepthRT || Time.frameCount-frame<24 ||
                Time.realtimeSinceStartup-start<2f) return false;
            if (!captured) {ScreenCapture.CaptureScreenshot(file);captured=true;return false;}
            if (!File.Exists(file) || new FileInfo(file).Length==0) return false;
            // Record the map texture separately from any zoom or cropping applied by the player's UI.
            var raw=Path.Combine(Folder,job.Id+"-floor.png");
            var previous=RenderTexture.active;
            var image=new Texture2D(draw.ColorRT.width,draw.ColorRT.height,TextureFormat.RGB24,false);
            try {
                RenderTexture.active=draw.ColorRT;
                image.ReadPixels(new Rect(0,0,image.width,image.height),0,0);
                File.WriteAllBytes(raw,image.EncodeToPNG());
            } finally {
                RenderTexture.active=previous;
                UnityEngine.Object.Destroy(image);
            }
            var view=UnityEngine.Object.FindObjectOfType<LocalMapBaseView>();
            result=new {files=new[]{file,raw},title=map.Title.Value,markers=map.MarkersVm.Count,
                imageScale=view?.m_Image?.rectTransform.localScale.x,
                blockScale=view?.m_Image?.rectTransform.parent.localScale.x,
                frameRect=new[]{draw.ScreenRect.x,draw.ScreenRect.y,draw.ScreenRect.z,draw.ScreenRect.w},
                width=draw.ColorRT.width,height=draw.ColorRT.height,audio,eventId,played,setting=game.CurrentlyLoadedArea.Setting.ToString(),
                lights=UnityEngine.Object.FindObjectsOfType<Light>().Where(l=>l.enabled && l.intensity>0)
                    .GroupBy(l=>l.gameObject.scene.name).Select(g=>new {scene=g.Key,count=g.Count()}).ToArray()};
            closing=true;
            Close();
            return false;
        },Close);
        ui.OpenLocalMap();
    }

    static void CameraAction(ActionState job,string command)
    {
        var rig=Game.Instance.UI.GetCameraRig();
        if (!rig || !rig.CameraZoom) throw new InvalidOperationException("camera_missing");
        var args=job.Args;
        var before=new View(rig);
        switch(command) {
            case "area_map":
                InspectMap(job);
                return;
            case "model_preview":
                if (mode != "lab") throw new InvalidOperationException("lab_only");
                var file = Path.Combine(Folder, job.Id);
                BladePoses.Preview(file, Unit(args), Number(args["angle"], -360, 360));
                job.Finish("ok", new { files = new[] { file + ".png", file + ".json" } });
                return;
            case "camera_reset":
                baseline?.Restore();
                baseline=null;
                break;
            case "camera_focus":
                var target=Unit(args);
                baseline ??= before;
                rig.ScrollToImmediately(target.Position);
                break;
            case "camera_zoom":
                var distance=Number(args["distance"],0,1);
                baseline ??= before;
                rig.CameraZoom.ZoomToImmediate(1-distance);
                break;
            case "camera_rotate":
                var angle=Number(args["angle"]);
                baseline ??= before;
                rig.RotateToImmediately(angle);
                break;
            case "screenshot":
            case "screenshot_turntable":
                bool series=command=="screenshot_turntable";
                var angles=series && args["angles"] is JArray a && a.Count>0 && a.Count<=12
                    ? a.Select(x=>Number(x)).ToArray() : null;
                if (series && angles==null) throw new ArgumentException("invalid_angles");
                var unit=series ? Unit(args) : null;
                var files=new string[angles?.Length ?? 1];
                var poses=new object[files.Length];
                int index=0, frame=0;
                LocalizationPack original=null, preview=null;
                float readyAt=0;
                if (args["locale"] != null) {
                    if (series || mode!="lab" || !Game.Instance.CurrentlyLoadedArea.IsGlobalMap)
                        throw new InvalidOperationException("world_preview_only");
                    var lang=(string)args["locale"] switch {
                        "ruRU"=>Locale.ruRU, "enGB"=>Locale.enGB, _=>throw new ArgumentException("invalid_locale")
                    };
                    // Like TokenProbe, resolve transient localized text without changing player settings.
                    original=LocalizationManager.CurrentPack;
                    if (original.Locale!=lang) {
                        preview=(LocalizationPack)HarmonyLib.AccessTools.Method(typeof(LocalizationManager),"LoadPack",
                            new[] {typeof(Locale)}).Invoke(null,new object[] {lang});
                        if (preview==null || preview.Locale!=lang) throw new InvalidOperationException("missing_locale");
                        LocalizationManager.CurrentPack=preview;
                        readyAt=Time.realtimeSinceStartup+0.8f;
                    }
                }
                void Restore() {
                    if (series) before.Restore();
                    if (preview==null) return;
                    LocalizationManager.CurrentPack=original;
                    preview.Dispose();
                    preview=null;
                }
                Begin(job,()=>{
                    if (frame==0) {
                        if (series) {
                            if (Unit(args)!=unit) throw new InvalidOperationException("target_changed");
                            rig.ScrollToImmediately(unit.Position);
                            rig.RotateToImmediately(angles[index]);
                        }
                        frame=Time.frameCount+6;
                    } else if (Time.frameCount>=frame && Time.realtimeSinceStartup>=readyAt && files[index]==null) {
                        files[index]=Path.Combine(Folder,job.Id+"-"+index+".png");
                        poses[index]=CameraInfo();
                        ScreenCapture.CaptureScreenshot(files[index]);
                    } else if (files[index]!=null && File.Exists(files[index]) && new FileInfo(files[index]).Length>0) {
                        if (++index<files.Length) {frame=0;return false;}
                        Restore();
                        cleanup=null;
                        job.Finish("ok",new {files,poses,locale=(string)args["locale"],restored=original==null || LocalizationManager.CurrentPack==original});
                        return true;
                    }
                    return false;
                },Restore);
                return;
            default: throw new ArgumentException("unsupported");
        }
        job.Finish("ok",CameraInfo());
    }
}
