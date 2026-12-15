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

namespace PathfinderToolkit;

// Only the explicitly staged, single-use profile can accept load/save commands.
internal static class SaveProfile
{
    private static string root, expected, fault, output;
    private static bool loading, requested, callback;
    private static volatile bool written;
    private static SaveInfo permit;
    private static FileStream input;
    private static string InputPath => Path.Combine(root,"Manual_1_PFKIT.zks");

    internal static void Initialize(string session)
    {
        var arg = Array.Find(Environment.GetCommandLineArgs(), a => a.StartsWith("-pfprofile=",StringComparison.Ordinal));
        if (arg == null) return;
        try
        {
            expected=arg.Substring("-pfprofile=".Length);
            root=Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.LocalApplicationData),
                "PathfinderToolkit","WotR",session);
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
            Patch(typeof(SaveManager),"DeleteSave",nameof(Skip));
            var stash=typeof(SaveManager).Assembly.GetType("Kingmaker.EntitySystem.Persistence.AreaDataStashDirectoryManager",true);
            Patch(stash,"DeleteUnusedStashFolders",nameof(Skip));
            Patch(stash,"InitStashFolder",nameof(Stash));
            var zip=typeof(SaveManager).Assembly.GetType("Kingmaker.EntitySystem.Persistence.ZipSaver",true);
            Patch(zip,"Save",nameof(CheckZip));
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

    private static void AfterWrite() => written=true;

    private static void CheckZip(string ___m_FolderName)
    {
        CheckDirectory();
        if (!requested || Path.GetDirectoryName(___m_FolderName)!=root ||
            !Path.GetFileName(___m_FolderName).EndsWith("_PFKITRESULT.zks",StringComparison.Ordinal))
            throw new IOException("Not the new toolkit slot");
        output=___m_FolderName;
    }

    private static bool OnlyNewSlot(SaveInfo saveInfo,ref IEnumerator<object> __result)
    {
        if (permit!=null && ReferenceEquals(permit,saveInfo) && !saveInfo.IsActuallySaved &&
            saveInfo.Type==SaveInfo.SaveType.Manual && saveInfo.Name=="PFKITRESULT")
        {
            permit=null;
            return true;
        }
        __result=Enumerable.Empty<object>().GetEnumerator();
        return false;
    }

    internal static bool Observe(Wire r)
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
        r.state=requested ? "saving" : "loading";
        r.reason=manager.CurrentState.ToString();
        if (game.IsLoadingSave || game.CurrentlyLoadedArea==null ||
            LoadingProcess.Instance.IsLoadingInProcess || manager.CurrentState!=SaveManager.State.None ||
            manager.CommitInProgress || game.Player?.MainCharacter.Value==null) return true;
        var player=game.Player;
        r.area=game.CurrentlyLoadedArea.AssetGuid.ToString();
        r.heroId=player.MainCharacter.Value.UniqueId;
        r.hero=player.MainCharacter.Value.CharacterName;
        r.party=player.PartyCharacters.Select(u=>u.Value.UniqueId).ToArray();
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
        TokenProbe.Observe(r, root);
        if (r.state=="blocked") return true;
        if (r.command!="save") return true;
        if (!manager.IsSaveAllowed(SaveInfo.SaveType.Manual) || game.IsFullScreenUI ||
            Directory.GetFiles(root).Length!=1 || !File.Exists(InputPath))
        {r.state="blocked";r.reason="save_unavailable";return true;}
        VerifyInput();
        permit=manager.CreateNewSave("PFKITRESULT");
        requested=true;
        if (!TokenProbe.Enabled) player.GainMoney(1);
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
        Patch(typeof(SavesStorageAccess),"Upload",nameof(NoUpload));
        Patch(typeof(SavesStorageAccess),"ForceUploadSave",nameof(Skip));
        Patch(typeof(SavesStorageAccess),"SaveAndUpload",nameof(Skip));
        Patch(typeof(SaveStorageAccessNewServer),"UploadLastSave",nameof(Skip));
        Patch(typeof(SaveStorageAccessNewServer),"UploadCreatedSave",nameof(Skip));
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
        if (input==null || !slots[0].CheckDlcAvailable())
        {r.state="blocked";r.reason="empty_or_missing_dlc";return;}
        VerifyInput();
        var menu=UnityEngine.Object.FindObjectOfType<MainMenu>();
        if (!menu) {r.state="blocked";r.reason="menu_missing";return;}
        loading=true;
        menu.LoadGame(slots[0]);
        r.state="loading";r.reason="selected_copy";
    }
}
