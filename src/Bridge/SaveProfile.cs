using System;
using System.IO;
using System.Linq;
using System.Collections.Generic;
using System.Security.Cryptography;
using System.Threading.Tasks;
using HarmonyLib;
using System.Reflection;
using System.Reflection.Emit;
using Kingmaker;
using Kingmaker.EntitySystem.Persistence;
using Kingmaker.EntitySystem.Persistence.SavesStorage;
#if !KINGMAKER
using Kingmaker.EntitySystem.Persistence.Versioning;
#endif

namespace PathfinderToolkit;

// Only the explicitly staged, single-use profile can accept load/save commands.
internal static partial class SaveProfile
{
    private static string root, expected, fault, output;
    private static string outputSuffix="_PFKITRESULT.zks";
    private static readonly bool RosterMode = Array.IndexOf(Environment.GetCommandLineArgs(), "-pfroster") >= 0;
    private static readonly bool ProgressionMode = Array.IndexOf(Environment.GetCommandLineArgs(), "-pfprogression") >= 0;
    private static readonly bool RecipeMode = Array.IndexOf(Environment.GetCommandLineArgs(), "-pfrecipe") >= 0;
    private static bool loading, requested, callback;
    private static volatile bool written;
    private static SaveInfo permit;
    private static FileStream input;
    private static string InputPath => Path.Combine(root,"Manual_1_PFKIT.zks");

#if !PLAYER_WITNESS
    internal static void Initialize(string session)
    {
        var arg = Array.Find(Environment.GetCommandLineArgs(), a => a.StartsWith("-pfprofile=",StringComparison.Ordinal));
        if (arg == null) return;
        Initialize(session, arg.Substring("-pfprofile=".Length));
    }
#endif
    internal static void Initialize(string session, string copyId)
    {
        try
        {
            expected=copyId;
            root=Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.LocalApplicationData),
                "PathfinderToolkit",Entry.Adapter,session);
            CheckDirectory();
            if (expected!="empty")
            {
                input=new FileStream(InputPath,FileMode.Open,FileAccess.Read,FileShare.Read);
                VerifyInput();
                UnityEngine.Application.quitting += () => input.Dispose();
            }
            var h=new Harmony("PathfinderToolkit.IsolatedProfile");
            void Patch(Type type,string method,string prefix)
            {
                h.Patch(AccessTools.Method(type,method),prefix:new HarmonyMethod(typeof(SaveProfile),prefix));
            }
            Patch(typeof(SaveManager),"SaveRoutine",nameof(OnlyNewSlot));
#if KINGMAKER
            foreach (var method in new[]{"Initialize","PullUpdates","RegisterSave","DeleteSave"})
                Patch(typeof(SteamSavesReplicator),method,nameof(Skip));
            foreach (var method in typeof(SaveManager).GetMethods().Where(m=>m.Name=="DeleteSave"))
                h.Patch(method,prefix:new HarmonyMethod(typeof(SaveProfile),nameof(Skip)));
            var stash=typeof(SaveManager).Assembly.GetType("Kingmaker.EntitySystem.Persistence.AreaDataStash",true);
            Patch(stash,"get_Folder",nameof(Stash));
#else
            Patch(typeof(SaveManager),"DeleteSave",nameof(Skip));
            var stash=typeof(SaveManager).Assembly.GetType("Kingmaker.EntitySystem.Persistence.AreaDataStashDirectoryManager",true);
            Patch(stash,"DeleteUnusedStashFolders",nameof(Skip));
            Patch(stash,"InitStashFolder",nameof(Stash));
#endif
            var zip=typeof(SaveManager).Assembly.GetType("Kingmaker.EntitySystem.Persistence.ZipSaver",true);
#if KINGMAKER
            Patch(zip,"Save",nameof(CheckKmWrite));
#else
            Patch(zip,"Save",nameof(CheckZip));
#endif
            h.Patch(AccessTools.Method(zip,"Save"),postfix:new HarmonyMethod(typeof(SaveProfile),nameof(AfterWrite)));
            Patch(zip,"Clear",nameof(CheckZip));
            Patch(zip,"RenameFile",nameof(Skip));
            foreach (var method in new[]{"get_SavePath","UpdateSaveListAsync","PrepareSave"})
                h.Patch(AccessTools.Method(typeof(SaveManager),method),
                    transpiler:new HarmonyMethod(typeof(SaveProfile),nameof(Redirect)));
            AccessTools.Field(typeof(SaveManager),"SaveFolderName").SetValue(null,root);
        }
        catch (Exception e) { fault=e.ToString(); }
    }

    // Mono can inline a static readonly string. Redirect the actual IL reads
    // in list enumeration and slot creation, before JIT compilation.
    private static string ProfilePath() => root;
    private static IEnumerable<CodeInstruction> Redirect(IEnumerable<CodeInstruction> instructions)
    {
        bool found=false;
        foreach (var inst in instructions)
        {
            if (inst.opcode==OpCodes.Ldsfld && inst.operand is FieldInfo field &&
                field.DeclaringType==typeof(SaveManager) && field.Name=="SaveFolderName")
            {
                inst.opcode=OpCodes.Call;
                inst.operand=AccessTools.Method(typeof(SaveProfile),nameof(ProfilePath));
                found=true;
            }
            yield return inst;
        }
        if (!found) throw new InvalidOperationException("Missing SaveFolderName in save path IL");
    }

    private static void CheckDirectory()
    {
        for (var d=new DirectoryInfo(root); d!=null; d=d.Parent)
            if (!d.Exists || (d.Attributes & FileAttributes.ReparsePoint)!=0)
                throw new IOException("Unsafe profile directory");
        foreach (var f in Directory.GetFileSystemEntries(root))
            if ((File.GetAttributes(f)&FileAttributes.ReparsePoint)!=0) throw new IOException("Unexpected link");
    }

    private static void VerifyInput()
    {
        input.Position=0;
        using var sha=SHA256.Create();
        if (BitConverter.ToString(sha.ComputeHash(input)).Replace("-","")!=expected)
            throw new IOException("Input hash changed");
    }

    private static bool Skip() => false;
    private static bool NoUpload(ref Task<string> __result)
    {
        __result=Task.FromResult<string>(null);
        return false;
    }

    private static bool Stash(ref string __result)
    {
        __result=Directory.CreateDirectory(root+"-areas").FullName;
        return false;
    }

    private static void AfterWrite() => written=output!=null;

    private static void CheckZip(string ___m_FolderName)
    {
        CheckDirectory();
        if (!requested || Path.GetDirectoryName(___m_FolderName)!=root ||
            !Path.GetFileName(___m_FolderName).EndsWith(outputSuffix,StringComparison.Ordinal))
            throw new IOException("Not the new toolkit slot");
        output=___m_FolderName;
    }

    private static bool OnlyNewSlot(SaveInfo saveInfo,ref IEnumerator<object> __result)
    {
        if (permit!=null && ReferenceEquals(permit,saveInfo) && !saveInfo.IsActuallySaved &&
            saveInfo.Type==SaveInfo.SaveType.Manual &&
            (saveInfo.Name=="PFKITRESULT" && outputSuffix=="_PFKITRESULT.zks" ||
             saveInfo.Name=="PFKITRESULT 1" && outputSuffix=="_PFKITRESULT_1.zks"))
        {
            permit=null;
            return true;
        }
        __result=Enumerable.Empty<object>().GetEnumerator();
        return false;
    }

    internal static bool Observe(Wire r, string arg = null)
    {
        if (fault!=null) {r.state="blocked";r.reason=fault;return true;}
        if (root==null)
        {
            if (r.command!="load" && r.command!="save") return false;
            r.state="blocked";r.reason="no_profile";return true;
        }
        var game=Game.Instance;
        if (game==null) {r.state="loading";r.reason="game";return true;}
        var manager=game.SaveManager;
        CheckDirectory();
        if (!string.Equals(Path.GetFullPath(manager.SavePath),root,StringComparison.OrdinalIgnoreCase))
        {r.state="blocked";r.reason="profile_mismatch";return true;}
        r.isolated=true;
        if (!loading) return false;
        r.saveRequested=requested;
        r.state=requested ? "saving" : "loading";
        r.loadTag=LoadingProcess.Instance.CurrentProcessTag.ToString();
        r.loadingScreen=LoadingProcess.Instance.IsLoadingScreenActive;
#if KINGMAKER
        if (game.CurrentlyLoadedArea==null || LoadingProcess.Instance.IsLoadingInProcess ||
            manager.CommitInProgress || game.Player?.MainCharacter.Value==null) return true;
#else
        r.reason=manager.CurrentState.ToString();
        if (game.IsLoadingSave || game.CurrentlyLoadedArea==null ||
            LoadingProcess.Instance.IsLoadingInProcess || manager.CurrentState!=SaveManager.State.None ||
            manager.CommitInProgress || game.Player?.MainCharacter.Value==null) return true;
#endif
        var player=game.Player;
        r.mode=game.CurrentMode.ToString();
        r.paused=game.IsPaused;
        r.inCombat=player.IsInCombat;
        r.area=game.CurrentlyLoadedArea.AssetGuid.ToString();
        r.heroId=player.MainCharacter.Value.UniqueId;
        r.hero=player.MainCharacter.Value.CharacterName;
        r.party=player.PartyCharacters.Select(u=>u.Value?.UniqueId).ToArray();
        r.gameId=player.GameId;
        r.money=player.Money;
        if (requested)
        {
            if (callback && written && output!=null && File.Exists(output))
            {r.state="saved";r.output=Path.GetFileName(output);}
            else if (callback) {r.state="failed";r.reason="commit_failed";}
            return true;
        }
        r.state="area_ready";
#if !PLAYER_WITNESS
        if (r.command=="story_prepare" && arg?.StartsWith("romance|",StringComparison.Ordinal)==true)
        {
#if KINGMAKER
            bool labAllowed=Story && !ReadOnly;
#else
            bool labAllowed=StoryProbe.Enabled;
#endif
            if (!labAllowed) {r.state="blocked";r.reason="romance_lab_required";}
            else RomanceLab.Prepare(r,arg,expected);
            return true;
        }
#endif
#if KINGMAKER
        if (r.command=="story_prepare") {r.state="blocked";r.reason="invalid_story_request";return true;}
        if (!ObserveQuest(r,arg)) return true;
        if (r.command!="save") return true;
        if (!manager.IsSaveAllowed() ||
#else
#if !PLAYER_WITNESS
        if ((RosterMode || ProgressionMode) && r.command == "control")
        {
            try
            {
                if (RosterMode && arg == "beacon_read")
                {
                    var matches = UnityEngine.Resources.FindObjectsOfTypeAll<UnityEngine.GameObject>()
                        .Where(o => o.name == "PfKit17.Caves1.Beacon" && o.scene.isLoaded).ToArray();
                    var obj = matches.FirstOrDefault();
                    var light = obj?.GetComponentInChildren<UnityEngine.Light>();
                    var t = obj?.transform;
                    r.control = Newtonsoft.Json.JsonConvert.SerializeObject(new {
                        count = matches.Length, scene = obj?.scene.name, active = obj?.activeInHierarchy,
                        position = t?.position.ToString(), yaw = t?.eulerAngles.y, scale = t?.localScale.ToString(),
                        error = t == null ? -1 : UnityEngine.Vector3.Distance(t.position, new UnityEngine.Vector3(117.2f,39.81f,153.57f)),
                        unitScale = t != null && t.localScale == UnityEngine.Vector3.one,
                        meshes = obj?.GetComponentsInChildren<UnityEngine.MeshRenderer>().Count(m => m.enabled && m.sharedMaterial.shader.isSupported),
                        point = light && light.isActiveAndEnabled && light.type == UnityEngine.LightType.Point,
                        range = light?.range, intensity = light?.intensity,
                        bundle = UnityEngine.AssetBundle.GetAllLoadedAssetBundles().Any(b => b.name == "pfkitbeacon.assets")
                    });
                    return true;
                }
                var methodName = ProgressionMode ? "PathfinderTestCompanion.Entry:ProgressionStep" : "PathfinderTestCompanion.Entry:RosterStep";
                var step = AccessTools.Method(methodName);
                if (step == null) throw new InvalidOperationException("sentry_missing");
                r.control = (string)step.Invoke(null, new object[] { arg });
            }
            catch (Exception ex) { r.state = "blocked"; r.reason = ex.GetBaseException().Message; }
            return true;
        }
        if (CombatLab.InTrial && r.command is "control" or "save" or "grant" or "story_prepare")
        {r.state="blocked";r.reason="combat_read_only_profile";return true;}
        if (r.command=="control") { Control.Handle(r,arg,expected); return true; }
        if (r.command is "combat_state" or "combat_trace" or "ability.use") { CombatLab.Handle(r,arg,expected); return true; }
        if (r.command=="area_units") { AreaProbe.Read(r, arg); return true; }
        if (r.command=="party_state") {
            PartyProbe.Read(r);
            if (Array.IndexOf(Environment.GetCommandLineArgs(), "-pfweapons") >= 0)
            {
                CheckDirectory();
                WeaponProbe.Write(Path.Combine(root, "weapons.json"));
                if (Array.IndexOf(Environment.GetCommandLineArgs(), "-pfbladeposes") >= 0)
                    BladePoses.Start(root);
            }
            return true;
        }
        if (r.command=="unit_state") { PartyProbe.ReadUnit(r, arg); return true; }
        if (r.command=="mod_state") return true;
        if (r.command=="ui_probe") return true;
        if (r.command=="blueprint_state") return true;
        TokenProbe.Observe(r, root);
        if (r.state=="blocked") return true;
        if (r.command=="story_prepare") { StoryProbe.Prepare(r,arg,expected); return true; }
        StoryProbe.Observe(r, arg);
        if (r.state=="blocked") return true;
#endif
        if (r.command!="save") return true;
        if (!manager.IsSaveAllowed(SaveInfo.SaveType.Manual) || game.IsFullScreenUI ||
#endif
            Directory.GetFiles(root).Length!=1 || !File.Exists(InputPath))
        {r.state="blocked";r.reason="save_unavailable";return true;}
        VerifyInput();
        permit=manager.CreateNewSave("PFKITRESULT");
        // The isolated input can itself be named PFKITRESULT. The game then adds a numeric suffix.
        if (permit.Name=="PFKITRESULT 1") outputSuffix="_PFKITRESULT_1.zks";
        else if (permit.Name!="PFKITRESULT")
        {r.state="blocked";r.reason="unexpected_save_name";permit=null;return true;}
        requested=true;
        r.saveRequested=true;
#if !KINGMAKER && !PLAYER_WITNESS
        if (!TokenProbe.Enabled && !StoryProbe.Enabled && !RecipeMode && !RosterMode && !ProgressionMode) player.GainMoney(1);
#endif
        game.SaveGame(permit,()=>callback=true);
        r.state="saving";
        return true;
    }

    private static bool uploadsBlocked;
    private static void BlockUploads()
    {
        if (uploadsBlocked) return;
        // The static settings constructor needs a fully initialized menu.
        var h=new Harmony("PathfinderToolkit.IsolatedProfile");
        void Patch(Type type,string method,string prefix) =>
            h.Patch(AccessTools.Method(type,method),prefix:new HarmonyMethod(typeof(SaveProfile),prefix));
#if KINGMAKER
        h.Patch(AccessTools.Method(typeof(SavesStorageAccess),"Upload",new[]{typeof(SaveInfo),typeof(SaveCreateDTO)}),
            prefix:new HarmonyMethod(typeof(SaveProfile),nameof(NoUpload)));
#else
        Patch(typeof(SavesStorageAccess),"Upload",nameof(NoUpload));
#endif
        Patch(typeof(SavesStorageAccess),"SaveAndUpload",nameof(Skip));
#if !KINGMAKER
        Patch(typeof(SavesStorageAccess),"ForceUploadSave",nameof(Skip));
        Patch(typeof(SaveStorageAccessNewServer),"UploadLastSave",nameof(Skip));
        Patch(typeof(SaveStorageAccessNewServer),"UploadCreatedSave",nameof(Skip));
#endif
        uploadsBlocked=true;
    }

    internal static void AtMenu(Wire r)
    {
        if (root==null) return;
        BlockUploads();
        var manager=Game.Instance.SaveManager;
        if (!manager.AreSavesUpToDate) {r.state="loading";r.reason="save_list";return;}
        var slots=manager.ToArray();
        r.slots=slots.Length;
        if (slots.Length!=(expected=="empty" ? 0 : 1) ||
            slots.Any(s=>s.FolderName!=InputPath || s.Type!=SaveInfo.SaveType.Manual))
        {r.state="blocked";r.reason="unexpected_slots";return;}
        if (r.command!="load") return;
#if KINGMAKER
        var problem=input==null ? "empty_or_missing_dlc" : KmLoadProblem(slots[0]);
        if (problem!=null) {r.state="blocked";r.reason=problem;return;}
#else
        if (input==null || !slots[0].CheckDlcAvailable())
        {r.state="blocked";r.reason="empty_or_missing_dlc";return;}
#endif
        VerifyInput();
#if !KINGMAKER
        // Match ThreadedGameLoader before committing to a load. Modded saves may require extra upgraders.
        if (slots[0].Versions==null) {r.state="blocked";r.reason="missing_save_versions";return;}
        try {JsonUpgradeSystem.ShouldPrioritisePlayer(slots[0]);}
        catch (JsonUpgradeException)
        {
            var unknown=slots[0].Versions.Except(JsonUpgradeSystem.KnownVersions);
            r.state="blocked";r.reason="unknown_save_versions "+string.Join(",",unknown);
            return;
        }
#endif
        var menu=UnityEngine.Object.FindObjectOfType<MainMenu>();
        if (!menu) {r.state="blocked";r.reason="menu_missing";return;}
#if !PLAYER_WITNESS
        StoryTimeline.Start(root);
#endif
        loading=true;
        menu.LoadGame(slots[0]);
        r.state="loading";r.reason="selected_copy";
    }
}
