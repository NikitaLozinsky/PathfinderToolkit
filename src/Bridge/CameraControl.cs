using System;
using System.IO;
using System.Linq;
using Kingmaker;
using Kingmaker.View;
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
        readonly float yaw,zoom;
        public View(CameraRig camera)
        {
            rig=camera;
            position=rig.transform.position;
            yaw=rig.transform.eulerAngles.y;
            zoom=rig.CameraZoom.CurrentNormalizePosition;
        }
        public void Restore()
        {
            if (!rig || !ReferenceEquals(Game.Instance.LoadedAreaState,scene) || Game.Instance.UI.GetCameraRig()!=rig)
                throw new InvalidOperationException("camera_changed");
            rig.ScrollToImmediately(position);
            rig.RotateToImmediately(yaw);
            rig.CameraZoom.ZoomToImmediate(zoom);
        }
    }

    static View baseline;
    static object CameraInfo()
    {
        var rig=Game.Instance.UI?.GetCameraRig();
        if (!rig || !rig.CameraZoom) return null;
        var p=rig.transform.position;
        return new {x=p.x,y=p.y,z=p.z,angle=rig.transform.eulerAngles.y,distance=1-rig.CameraZoom.CurrentNormalizePosition};
    }

    static void CameraAction(ActionState job,string command)
    {
        var rig=Game.Instance.UI.GetCameraRig();
        if (!rig || !rig.CameraZoom) throw new InvalidOperationException("camera_missing");
        var args=job.Args;
        var before=new View(rig);
        switch(command) {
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
                Begin(job,()=>{
                    if (frame==0) {
                        if (series) {
                            if (Unit(args)!=unit) throw new InvalidOperationException("target_changed");
                            rig.ScrollToImmediately(unit.Position);
                            rig.RotateToImmediately(angles[index]);
                        }
                        frame=Time.frameCount+6;
                    } else if (Time.frameCount>=frame && files[index]==null) {
                        files[index]=Path.Combine(Folder,job.Id+"-"+index+".png");
                        poses[index]=CameraInfo();
                        ScreenCapture.CaptureScreenshot(files[index]);
                    } else if (files[index]!=null && File.Exists(files[index]) && new FileInfo(files[index]).Length>0) {
                        if (++index<files.Length) {frame=0;return false;}
                        if (series) before.Restore();
                        cleanup=null;
                        job.Finish("ok",new {files,poses});
                        return true;
                    }
                    return false;
                },series ? before.Restore : null);
                return;
            default: throw new ArgumentException("unsupported");
        }
        job.Finish("ok",CameraInfo());
    }
}
