"""Offline acceptance tests for 13.2.2 Harmony & Owlcat patch overlap map.

Compiles synthetic target + mod C# assemblies in a temporary directory (no game
installation needed), indexes the target Managed directory with `api.build`,
and verifies overload separation, shared-target grouping & ordering, dynamic
TargetMethods, lost arguments, disabled/unknown mod states, decompiled version
checks, and Owlcat blueprint GUID + field comparison.
"""
from contextlib import closing
import json
from pathlib import Path
import sqlite3
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src/Metadata"))
import api
import patch_map as pm


HARMONY_STUB_CS = """
using System;
using System.Collections.Generic;
using System.Reflection;

namespace HarmonyLib
{
    public enum MethodType { Normal, Getter, Setter, Constructor, StaticConstructor, Enumerator, Async }
    public enum ArgumentType { Normal, Ref, Out, Pointer }

    public static class Priority
    {
        public const int Last = 0;
        public const int Low = 200;
        public const int Normal = 400;
        public const int High = 600;
        public const int First = 800;
    }

    [AttributeUsage(AttributeTargets.Class | AttributeTargets.Method, AllowMultiple = true)]
    public class HarmonyPatch : Attribute
    {
        public Type declaringType;
        public string methodName;
        public MethodType? methodType;
        public Type[] argumentTypes;
        public ArgumentType[] argumentVariations;

        public HarmonyPatch() { }
        public HarmonyPatch(Type declaringType) { this.declaringType = declaringType; }
        public HarmonyPatch(Type declaringType, string methodName) { this.declaringType = declaringType; this.methodName = methodName; }
        public HarmonyPatch(Type declaringType, string methodName, Type[] argumentTypes) { this.declaringType = declaringType; this.methodName = methodName; this.argumentTypes = argumentTypes; }
        public HarmonyPatch(Type declaringType, string methodName, Type[] argumentTypes, ArgumentType[] argumentVariations) { this.declaringType = declaringType; this.methodName = methodName; this.argumentTypes = argumentTypes; this.argumentVariations = argumentVariations; }
        public HarmonyPatch(Type declaringType, MethodType methodType) { this.declaringType = declaringType; this.methodType = methodType; }
        public HarmonyPatch(string methodName) { this.methodName = methodName; }
        public HarmonyPatch(string methodName, Type[] argumentTypes) { this.methodName = methodName; this.argumentTypes = argumentTypes; }
        public HarmonyPatch(Type[] argumentTypes) { this.argumentTypes = argumentTypes; }
    }

    [AttributeUsage(AttributeTargets.Class | AttributeTargets.Method)]
    public class HarmonyPriority : Attribute { public HarmonyPriority(int priority) { } }

    [AttributeUsage(AttributeTargets.Class | AttributeTargets.Method)]
    public class HarmonyBefore : Attribute { public HarmonyBefore(params string[] before) { } }

    [AttributeUsage(AttributeTargets.Class | AttributeTargets.Method)]
    public class HarmonyAfter : Attribute { public HarmonyAfter(params string[] after) { } }

    [AttributeUsage(AttributeTargets.Method)] public class HarmonyPrefix : Attribute { }
    [AttributeUsage(AttributeTargets.Method)] public class HarmonyPostfix : Attribute { }
    [AttributeUsage(AttributeTargets.Method)] public class HarmonyTranspiler : Attribute { }
    [AttributeUsage(AttributeTargets.Method)] public class HarmonyFinalizer : Attribute { }
    [AttributeUsage(AttributeTargets.Method)] public class HarmonyTargetMethods : Attribute { }

    [AttributeUsage(AttributeTargets.Method | AttributeTargets.Parameter, AllowMultiple = true)]
    public class HarmonyArgument : Attribute
    {
        public HarmonyArgument(string originalName) { }
        public HarmonyArgument(int index) { }
        public HarmonyArgument(string originalName, string newName) { }
    }

    public class Harmony
    {
        public Harmony(string id) { }
        public void Patch(MethodBase original) { }
    }
}
"""

GAME_ASSEMBLY_CS = """
using System.Reflection;
[assembly: AssemblyVersion("2.7.0.0")]

namespace Kingmaker.RuleSystem
{
    public class BaseRule
    {
        protected int m_BaseBonus;
        public virtual void Apply() { }
    }

    public class DamageRule : BaseRule
    {
        private int m_Multiplier;
        public int Compute(int amount) => amount * m_Multiplier;
        public int Compute(string formula) => formula.Length;
        public int Compute(ref int amount) => amount;
    }
}
"""

MOD_ALPHA_CS = """
using System.Collections.Generic;
using System.Reflection;
using HarmonyLib;
using Kingmaker.RuleSystem;

namespace ModAlpha
{
    public static class Entry
    {
        public static void Init()
        {
            var h = new Harmony("com.test.alpha");
        }
    }

    // Class + method attribute split, targets Compute(int), high priority bool prefix skipping original
    [HarmonyPatch(typeof(DamageRule))]
    [HarmonyPriority(Priority.High)]
    public static class Patch_Compute_Int_Alpha
    {
        [HarmonyPatch("Compute", new[] { typeof(int) })]
        public static bool Prefix(DamageRule __instance, int amount, int ___m_BaseBonus, ref int __result)
        {
            if (amount < 0) { __result = ___m_BaseBonus; return false; }
            return true;
        }
    }

    // Dynamic patch via TargetMethods -> must stay unknown, never guessed
    [HarmonyPatch]
    public static class Patch_Dynamic_Alpha
    {
        [HarmonyTargetMethods]
        public static IEnumerable<MethodBase> FindTargets() => null!;
        public static void Postfix() { }
    }
}
"""

MOD_BETA_CS = """
using HarmonyLib;
using Kingmaker.RuleSystem;

namespace ModBeta
{
    public static class Entry
    {
        public static void Init()
        {
            var h = new Harmony("com.test.beta");
        }
    }

    // Same overload Compute(int) as ModAlpha, explicitly ordered after ModAlpha
    [HarmonyPatch(typeof(DamageRule), "Compute", new[] { typeof(int) })]
    [HarmonyAfter("com.test.alpha")]
    public static class Patch_Compute_Int_Beta
    {
        public static void Postfix(int amount, ref int __result) { __result += amount; }
    }

    // Different overload Compute(string) -> MUST NOT overlap with ModAlpha's Compute(int)!
    // Also exercises Harmony 2 pass-through postfix (`int currentResult` as first param of non-void Postfix).
    [HarmonyPatch(typeof(DamageRule), "Compute", new[] { typeof(string) })]
    public static class Patch_Compute_String_Beta
    {
        public static int Postfix(int currentResult, string formula) => currentResult + formula.Length;
    }

    // Lost argument test: 'nonExistentArg' is not in BaseRule.Apply()
    [HarmonyPatch(typeof(DamageRule), "Apply")]
    public static class Patch_Apply_LostArg_Beta
    {
        public static void Postfix(int nonExistentArg, int ___m_GhostField) { }
    }
}
"""

MOD_GAMMA_DISABLED_CS = """
using HarmonyLib;
using Kingmaker.RuleSystem;

namespace ModGamma
{
    // Disabled mod also patching Compute(string) -> must only produce inactive_overlap, not active overlap
    [HarmonyPatch(typeof(DamageRule), "Compute", new[] { typeof(string) })]
    public static class Patch_Compute_String_Gamma
    {
        public static bool Prefix() => false;
    }
}
"""

MOD_DELTA_UNKNOWN_CS = """
using HarmonyLib;
using Kingmaker.RuleSystem;

namespace ModDelta
{
    // Mod absent from Params.xml -> state='unknown', and unordered skipping prefix on Compute(int) -> high_interference
    [HarmonyPatch(typeof(DamageRule), "Compute", new[] { typeof(int) })]
    public static class Patch_Compute_Int_Delta
    {
        public static bool Prefix() => false;
    }
}
"""


def _compile_dll(work_dir: Path, name: str, code: str, refs=()):
    proj_dir = work_dir / f"src_{name}"
    proj_dir.mkdir(parents=True, exist_ok=True)
    out_dir = work_dir / f"bin_{name}"
    ref_items = "\n".join(
        f'<Reference Include="{r.stem}"><HintPath>{r}</HintPath><Private>false</Private></Reference>'
        for r in refs
    )
    csproj = f"""<Project Sdk="Microsoft.NET.Sdk">
  <PropertyGroup>
    <TargetFramework>net8.0</TargetFramework>
    <AssemblyName>{name}</AssemblyName>
    <GenerateAssemblyInfo>false</GenerateAssemblyInfo>
    <ImplicitUsings>disable</ImplicitUsings>
    <Nullable>disable</Nullable>
  </PropertyGroup>
  <ItemGroup>{ref_items}</ItemGroup>
</Project>"""
    (proj_dir / f"{name}.csproj").write_text(csproj, encoding="utf-8")
    (proj_dir / f"{name}.cs").write_text(code, encoding="utf-8")
    subprocess.run(
        ["dotnet", "build", str(proj_dir / f"{name}.csproj"), "-c", "Release", "-o", str(out_dir), "--nologo", "-v", "q"],
        check=True,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
    )
    return out_dir / f"{name}.dll"


class PatchMapTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls._tmp = TemporaryDirectory()
        root = Path(cls._tmp.name)
        cls.root = root

        # Build synthetic 0Harmony + Assembly-CSharp + 4 mod DLLs
        harmony_dll = _compile_dll(root, "0Harmony", HARMONY_STUB_CS)
        game_dll = _compile_dll(root, "Assembly-CSharp", GAME_ASSEMBLY_CS)
        alpha_dll = _compile_dll(root, "ModAlpha", MOD_ALPHA_CS, refs=(harmony_dll, game_dll))
        beta_dll = _compile_dll(root, "ModBeta", MOD_BETA_CS, refs=(harmony_dll, game_dll))
        gamma_dll = _compile_dll(root, "ModGamma", MOD_GAMMA_DISABLED_CS, refs=(harmony_dll, game_dll))
        delta_dll = _compile_dll(root, "ModDelta", MOD_DELTA_UNKNOWN_CS, refs=(harmony_dll, game_dll))

        # Build real API SQLite index from Managed folder
        cls.managed_dir = root / "Managed"
        cls.managed_dir.mkdir()
        (cls.managed_dir / "Assembly-CSharp.dll").write_bytes(game_dll.read_bytes())
        cls.api_db = root / "WOTR-api.sqlite"
        api.build("WOTR", cls.managed_dir, cls.api_db)

        # Create matching decompiled tree
        cls.decompiled_dir = root / "decompiled"
        (cls.decompiled_dir / "Properties").mkdir(parents=True)
        (cls.decompiled_dir / "Properties/AssemblyInfo.cs").write_text(
            '[assembly: System.Reflection.AssemblyVersion("2.7.0.0")]\n', encoding="utf-8"
        )
        (cls.decompiled_dir / "Kingmaker.RuleSystem").mkdir(parents=True)
        (cls.decompiled_dir / "Kingmaker.RuleSystem/DamageRule.cs").write_text(
            "namespace Kingmaker.RuleSystem;\npublic class DamageRule : BaseRule {\n}\n", encoding="utf-8"
        )
        (cls.decompiled_dir / "Kingmaker.RuleSystem/BaseRule.cs").write_text(
            "namespace Kingmaker.RuleSystem;\npublic class BaseRule {\n}\n", encoding="utf-8"
        )

        # Create minimal blueprint SQLite index with two vanilla blueprints
        cls.bp_db = root / "WOTR.sqlite"
        cls.guid_shared_distinct = "a" * 32
        cls.guid_shared_conflict = "b" * 32
        cls.guid_array_concat = "c" * 32
        with closing(sqlite3.connect(cls.bp_db)) as db:
            db.executescript("""
                create table metadata(key text primary key, value text);
                create table objects(id integer primary key, guid text, name text, kind text, path text);
                insert into metadata values('revision', 'test-rev-13-2-2');
            """)
            db.execute("insert into objects values(1, ?, 'FeatDistinct', 'BlueprintFeature', 'Feats/FeatDistinct.jbp')", (cls.guid_shared_distinct,))
            db.execute("insert into objects values(2, ?, 'FeatConflict', 'BlueprintFeature', 'Feats/FeatConflict.jbp')", (cls.guid_shared_conflict,))
            db.execute("insert into objects values(3, ?, 'FeatConcat', 'BlueprintFeature', 'Feats/FeatConcat.jbp')", (cls.guid_array_concat,))
            db.commit()

        # Populate UMM Mods directory & Params.xml (Alpha=enabled, Beta=enabled, Gamma=disabled, Delta=omitted->unknown)
        cls.umm_dir = root / "Mods"
        for mid, dll in (("ModAlpha", alpha_dll), ("ModBeta", beta_dll), ("ModGamma", gamma_dll), ("ModDelta", delta_dll)):
            mdir = cls.umm_dir / mid
            mdir.mkdir(parents=True)
            (mdir / "Info.json").write_text(
                json.dumps({"Id": mid, "Version": "1.0.0", "AssemblyName": f"{mid}.dll"}), encoding="utf-8"
            )
            (mdir / f"{mid}.dll").write_bytes(dll.read_bytes())

        cls.umm_params = root / "Params.xml"
        cls.umm_params.write_text(
            """<?xml version="1.0" encoding="utf-8"?>
<Param><ModParams>
  <Mod Id="ModAlpha" Enabled="true" />
  <Mod Id="ModBeta" Enabled="true" />
  <Mod Id="ModGamma" Enabled="false" />
</ModParams></Param>""",
            encoding="utf-8",
        )

        # Populate OMM Modifications directory & settings
        cls.omm_dir = root / "Modifications"
        for omid in ("OmmOne", "OmmTwo", "OmmOff"):
            odir = cls.omm_dir / omid
            (odir / "Blueprints").mkdir(parents=True)
            (odir / "OwlcatModificationManifest.json").write_text(
                json.dumps({"UniqueName": omid, "Version": "1.0"}), encoding="utf-8"
            )

        # OmmOne: patches guid_shared_distinct.m_DisplayName, guid_shared_conflict.m_Icon, guid_array_concat.Components (Concat)
        (cls.omm_dir / "OmmOne/OwlcatModificationSettings.json").write_text(
            json.dumps({
                "BlueprintPatches": [
                    {"Guid": cls.guid_shared_distinct, "Filename": "Distinct.patch"},
                    {"Guid": cls.guid_shared_conflict, "Filename": "Conflict.patch"},
                    {"Guid": cls.guid_array_concat, "Filename": "Concat.patch"},
                ]
            }),
            encoding="utf-8",
        )
        # Include trailing commas & comments to verify lenient Owlcat JSON parsing
        (cls.omm_dir / "OmmOne/Blueprints/Distinct.patch").write_text(
            '{\n  // changes only display name\n  "m_DisplayName": { "m_Key": "key_one", },\n}', encoding="utf-8"
        )
        (cls.omm_dir / "OmmOne/Blueprints/Conflict.patch").write_text(
            '{"m_Icon": {"guid": "1111", "fileid": 21300000}}', encoding="utf-8"
        )
        (cls.omm_dir / "OmmOne/Blueprints/Concat.patch").write_text(
            '{"_#ArrayMergeSettings": "Concat", "Components": [{"name": "c1"}]}', encoding="utf-8"
        )

        # OmmTwo: patches guid_shared_distinct.m_Icon (DIFFERENT field!), guid_shared_conflict.m_Icon (SAME field!), guid_array_concat.Components (Concat)
        (cls.omm_dir / "OmmTwo/OwlcatModificationSettings.json").write_text(
            json.dumps({
                "BlueprintPatches": [
                    {"Guid": cls.guid_shared_distinct, "Filename": "Distinct.patch"},
                    {"Guid": cls.guid_shared_conflict, "Filename": "Conflict.patch"},
                    {"Guid": cls.guid_array_concat, "Filename": "Concat.patch"},
                ]
            }),
            encoding="utf-8",
        )
        (cls.omm_dir / "OmmTwo/Blueprints/Distinct.patch").write_text(
            '{"m_Icon": {"guid": "2222", "fileid": 21300000}}', encoding="utf-8"
        )
        (cls.omm_dir / "OmmTwo/Blueprints/Conflict.patch").write_text(
            '{"m_Icon": {"guid": "9999", "fileid": 21300000}}', encoding="utf-8"
        )
        (cls.omm_dir / "OmmTwo/Blueprints/Concat.patch").write_text(
            '{"_#ArrayMergeSettings": "Concat", "Components": [{"name": "c2"}]}', encoding="utf-8"
        )

        # OmmOff (disabled): patches guid_shared_distinct.m_DisplayName -> inactive
        (cls.omm_dir / "OmmOff/OwlcatModificationSettings.json").write_text(
            json.dumps({"BlueprintPatches": [{"Guid": cls.guid_shared_distinct, "Filename": "Off.patch"}]}),
            encoding="utf-8",
        )
        (cls.omm_dir / "OmmOff/Blueprints/Off.patch").write_text(
            '{"m_DisplayName": {"m_Key": "off_key"}}', encoding="utf-8"
        )

        cls.omm_settings = root / "OwlcatModificationManagerSettings.json"
        cls.omm_settings.write_text(
            json.dumps({"EnabledModifications": ["OmmOne", "OmmTwo"]}), encoding="utf-8"
        )

    @classmethod
    def tearDownClass(cls):
        cls._tmp.cleanup()

    def _run_map(self, **overrides):
        kwargs = dict(
            umm_dirs=[self.umm_dir],
            umm_params=self.umm_params,
            omm_dirs=[self.omm_dir],
            omm_settings=self.omm_settings,
            api_db=self.api_db,
            bp_db=self.bp_db,
            managed_dir=self.managed_dir,
            decompiled_dir=self.decompiled_dir,
        )
        kwargs.update(overrides)
        return pm.build_patch_map("WOTR", **kwargs)

    def test_overloads_separated_and_shared_target_grouped(self):
        # Filter to enabled mods ModAlpha & ModBeta first to verify clean ordering & overload split
        rep = self._run_map(filter_mods=["ModAlpha", "ModBeta"])
        self.assertEqual(rep["environment"]["apiIndex"]["status"], "current")
        self.assertEqual(rep["environment"]["decompiled"]["status"], "current")

        targets = {t["signature"]: t for t in rep["harmony"]["targets"]}
        int_sig = "System.Int32 Kingmaker.RuleSystem.DamageRule::Compute(System.Int32)"
        str_sig = "System.Int32 Kingmaker.RuleSystem.DamageRule::Compute(System.String)"
        apply_sig = "System.Void Kingmaker.RuleSystem.BaseRule::Apply()"

        self.assertIn(int_sig, targets)
        self.assertIn(str_sig, targets)
        self.assertIn(apply_sig, targets)

        # Compute(string) has ONLY ModBeta -> NOT in overlaps!
        self.assertEqual(targets[str_sig]["mods"], ["ModBeta"])
        # Compute(int) groups ModAlpha and ModBeta together in priority/HarmonyAfter order
        self.assertEqual(targets[int_sig]["mods"], ["ModAlpha", "ModBeta"])
        self.assertEqual(targets[int_sig]["source"]["source"], "type_declaration")
        self.assertEqual(targets[int_sig]["source"]["file"], "Kingmaker.RuleSystem/DamageRule.cs")

        overlaps = rep["harmony"]["overlaps"]
        self.assertEqual(len(overlaps), 1)
        ov = overlaps[0]
        self.assertEqual(ov["signature"], int_sig)
        self.assertEqual([p["modId"] for p in ov["patches"]], ["ModAlpha", "ModBeta"])
        # Ordered via [HarmonyAfter("com.test.alpha")] + Priority.High -> potential_overlap, not unordered interference
        self.assertEqual(ov["classification"], "potential_overlap")
        self.assertIn("ordered_prefix_can_skip_original", ov["reasons"])

    def test_dynamic_target_stays_unknown_and_lost_arguments_detected(self):
        rep = self._run_map()
        dyn = rep["harmony"]["dynamicPatches"]
        self.assertEqual(len(dyn), 1)
        self.assertEqual(dyn[0]["modId"], "ModAlpha")
        self.assertEqual(dyn[0]["reason"], "TargetMethods")
        self.assertEqual(dyn[0]["targetStatus"], "unknown")

        # Lost argument on BaseRule::Apply (nonExistentArg and ___m_GhostField), whereas ___m_BaseBonus in ModAlpha is valid!
        lost = rep["harmony"]["lostArguments"]
        self.assertEqual(len(lost), 1)
        self.assertEqual(lost[0]["modId"], "ModBeta")
        missing_names = {(m["kind"], m["target"]) for m in lost[0]["missingArguments"]}
        self.assertEqual(missing_names, {("missing_parameter", "nonExistentArg"), ("missing_field", "m_GhostField")})

    def test_disabled_and_unknown_mod_states_and_interference(self):
        rep = self._run_map()
        states = {m["modId"]: m["state"] for m in rep["mods"]}
        self.assertEqual(states["ModAlpha"], "enabled")
        self.assertEqual(states["ModBeta"], "enabled")
        self.assertEqual(states["ModGamma"], "disabled")
        self.assertEqual(states["ModDelta"], "unknown")
        self.assertEqual(states["OmmOne"], "enabled")
        self.assertEqual(states["OmmTwo"], "enabled")
        self.assertEqual(states["OmmOff"], "disabled")

        ov_by_sig = {o["signature"]: o for o in rep["harmony"]["overlaps"]}
        int_sig = "System.Int32 Kingmaker.RuleSystem.DamageRule::Compute(System.Int32)"
        str_sig = "System.Int32 Kingmaker.RuleSystem.DamageRule::Compute(System.String)"

        # ModGamma is disabled -> Compute(string) overlap between ModBeta and ModGamma is inactive_overlap
        self.assertEqual(ov_by_sig[str_sig]["classification"], "inactive_overlap")
        self.assertEqual(ov_by_sig[str_sig]["disabledMods"], ["ModGamma"])

        # ModDelta (unknown state) has unordered skipping prefix on Compute(int) -> high_interference + unknown_participants
        self.assertEqual(ov_by_sig[int_sig]["classification"], "high_interference")
        self.assertEqual(ov_by_sig[int_sig]["stateCertainty"], "unknown_participants")
        self.assertTrue(rep["liveBridge"]["needed"])
        self.assertFalse(rep["liveBridge"]["queried"])

    def test_owlcat_guid_distinct_fields_vs_field_conflict(self):
        rep = self._run_map(filter_mods=["OmmOne", "OmmTwo"])
        ov_by_guid = {o["guid"]: o for o in rep["owlcat"]["overlaps"]}

        # Same GUID, two DIFFERENT fields (m_DisplayName vs m_Icon) -> shared_guid_distinct_fields, not a conflict!
        distinct = ov_by_guid[self.guid_shared_distinct]
        self.assertEqual(distinct["classification"], "shared_guid_distinct_fields")
        self.assertFalse(distinct["isProvenConflict"])
        self.assertEqual(distinct["overlappingFields"], [])

        # Same GUID, SAME field (m_Icon vs m_Icon) -> proven field_conflict!
        conflict = ov_by_guid[self.guid_shared_conflict]
        self.assertEqual(conflict["classification"], "field_conflict")
        self.assertTrue(conflict["isProvenConflict"])
        self.assertEqual(len(conflict["overlappingFields"]), 1)
        self.assertEqual(conflict["overlappingFields"][0]["fieldA"], "Data.m_Icon")

        # Same GUID, array Components with Concat + Concat -> potential_overlap (order-dependent append, not overwrite)
        concat_ov = ov_by_guid[self.guid_array_concat]
        self.assertEqual(concat_ov["classification"], "potential_overlap")
        self.assertFalse(concat_ov["isProvenConflict"])

    def test_decompiled_version_mismatch_flagged(self):
        bad_dec = self.root / "decompiled_mismatch"
        (bad_dec / "Properties").mkdir(parents=True, exist_ok=True)
        (bad_dec / "Properties/AssemblyInfo.cs").write_text(
            '[assembly: System.Reflection.AssemblyVersion("2.6.0.0")]\n', encoding="utf-8"
        )
        rep = self._run_map(decompiled_dir=bad_dec, filter_mods=["ModAlpha"])
        self.assertEqual(rep["environment"]["decompiled"]["status"], "version_mismatch")
        self.assertEqual(rep["environment"]["decompiled"]["version"], "2.6.0.0")


if __name__ == "__main__":
    unittest.main()
