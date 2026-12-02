# ABOUTME: Checks the choices Settings > Assistants offers: subscription plans, model families and recommendations.
# ABOUTME: Reads the kit's models files through the hub service and runs the page's choice code in Node.

import json
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TRACKER = ROOT / "tracker"
TEMPLATES = TRACKER / "templates"
NODE = shutil.which("node")
sys.path.insert(0, str(TRACKER))

import hub_service as hs  # noqa: E402

ROLES = ["Orchestrator", "Helper", "Reviewer", "Decision audit"]


class TestModelsFiles(unittest.TestCase):
    """The owner's lists: plans per maker, families top first, no versions and no other names.

    Antigravity was checked again on 2 December 2026. The other lists stay as checked on 30 November 2026."""

    @classmethod
    def setUpClass(cls):
        cls.models = hs.model_lists()

    def plans(self, host):
        return [(p["name"], p["tier"]) for p in self.models[host]["plans"]]

    def families(self, host):
        return [(f["id"], f["name"]) for f in self.models[host]["families"]]

    def test_each_assistant_has_its_makers_plans_with_a_tier(self):
        self.assertEqual(self.plans("claude"), [("Free", "base"), ("Pro", "base"), ("Max", "high"), ("Ultra", "high"),
                                                ("Team Standard", "base"), ("Team Premium", "high"), ("Enterprise", "high")])
        self.assertEqual(self.plans("codex"), [("Free", "base"), ("Go", "base"), ("Plus", "base"), ("Pro 100", "high"),
                                               ("Pro 200", "high"), ("Pro 500", "high"), ("Business", "base"),
                                               ("Business Premium", "high"), ("Enterprise", "high")])
        self.assertEqual(self.plans("antigravity"), [("Free", "base"), ("Google AI Plus", "base"), ("Google AI Pro trial", "base"),
                                                     ("Google AI Pro paid", "high"), ("Google AI Ultra", "high"), ("Gemini Enterprise", "high")])
        self.assertEqual(self.plans("grok"), [("Free", "base"), ("Plus", "base"), ("Premium", "high"), ("Super", "high"), ("Ultra", "high")])

    def test_grok_plans_are_the_x_subscription_with_its_prices_and_no_earlier_names(self):
        grok = {p["name"]: p for p in self.models["grok"]["plans"]}
        self.assertEqual([grok[n]["label"] for n in ("Free", "Plus", "Premium", "Super", "Ultra")],
                         ["Free", "Plus ($8 a month)", "Premium ($30 a month, 4x Plus)", "Super ($100 a month, 15x Plus)",
                          "Ultra ($200 a month, 50x Plus)"])
        # xAI's pages keep SuperGrok and the legacy plans as plans of their own, so none is an earlier name of these.
        self.assertEqual([p["aliases"] for p in grok.values()], [[]] * 5)

    def test_a_plan_shows_its_price_and_allowance_and_keeps_its_earlier_names(self):
        claude = {p["name"]: p for p in self.models["claude"]["plans"]}
        self.assertEqual(claude["Max"]["label"], "Max ($100 a month, 5x Pro)")
        self.assertIn("Max 20x", claude["Ultra"]["aliases"])
        self.assertEqual(claude["Free"]["label"], "Free")

    def test_a_plan_without_the_coding_assistant_or_with_a_small_allowance_is_marked(self):
        access = {h: {p["name"]: p["access"] for p in self.models[h]["plans"]} for h in ("claude", "codex", "antigravity", "grok")}
        # From the makers' pages on 30 November 2026: Claude Code needs a paid plan; Codex and Antigravity include a
        # small allowance on Free.
        self.assertEqual(access["claude"]["Free"], "none")
        self.assertEqual(access["codex"]["Free"], "limited")
        self.assertEqual(access["antigravity"]["Free"], "limited")
        self.assertEqual(access["claude"]["Pro"], "")
        # x.ai/pricing, 30 November 2026: Free has "Limited Grok Build agent requests"; Plus and above include it.
        self.assertEqual(access["grok"], {"Free": "limited", "Plus": "", "Premium": "", "Super": "", "Ultra": ""})
        src = (TRACKER / "templates" / "scripts" / "settings.js").read_text(encoding="utf-8")
        self.assertIn('kitT("plan access "+k', src)
        en = (TRACKER.parent / "languages" / "interface" / "en.md").read_text(encoding="utf-8").replace("\r\n", "\n")
        self.assertIn("- plan access none = {assistant} is not included in the {plan} plan", en)

    def test_only_families_top_first_and_no_versions_or_patterns(self):
        self.assertEqual(self.families("claude"), [("fable", "Fable"), ("opus", "Opus"), ("sonnet", "Sonnet"), ("haiku", "Haiku")])
        self.assertEqual(self.families("codex"), [("astra", "Astra"), ("sol", "Sol"), ("terra", "Terra"), ("luna", "Luna")])
        self.assertEqual(self.families("antigravity"), [("neon", "Neon"), ("carbon", "Carbon"), ("opus", "Opus"), ("sonnet", "Sonnet"),
                                                       ("hydrogen", "Hydrogen"), ("argon", "Argon"), ("flash", "Flash")])
        # Grok Build is the app; xAI lists Grok and Composer as the models it offers.
        self.assertEqual(self.families("grok"), [("grok", "Grok"), ("composer", "Composer")])
        for host, data in self.models.items():
            self.assertEqual(sorted(k for k in data if k != "billed_apart"), ["families", "plans", "recommend"], host)
        # Premium and above can use models the subscription does not include. They stay out of the family list.
        self.assertEqual(self.models["grok"]["billed_apart"]["plan"], "Premium")
        self.assertIn("Muse Wonder", self.models["grok"]["billed_apart"]["models"])
        raw = "".join(p.read_text(encoding="utf-8") for p in (TRACKER / "models").glob("*.json"))
        self.assertNotIn("gpt", raw.lower())
        self.assertNotIn('"versions"', raw)

    def test_recommendations_per_role_and_tier(self):
        want = {
            "claude": {"Orchestrator": (["fable", "opus"], ["fable", "opus"]), "Helper": (["sonnet"], ["opus"]),
                       "Reviewer": (["opus"], ["opus"]), "Decision audit": (["opus"], ["opus"])},
            "codex": {"Orchestrator": (["astra", "sol"], ["astra", "sol"]), "Helper": (["terra"], ["sol"]),
                      "Reviewer": (["astra"], ["astra"]), "Decision audit": (["astra"], ["astra"])},
            "antigravity": {"Orchestrator": (["hydrogen"], ["neon", "carbon"]), "Helper": (["hydrogen"], ["hydrogen"]),
                            "Reviewer": (["hydrogen"], ["neon"]), "Decision audit": (["hydrogen"], ["neon"])},
            "grok": {"Orchestrator": (["grok"], ["grok"]), "Helper": (["composer"], ["grok"]),
                     "Reviewer": (["grok"], ["grok"]), "Decision audit": (["grok"], ["grok"])},
        }
        for host, roles in want.items():
            rec = self.models[host]["recommend"]
            self.assertEqual(sorted(rec), sorted(ROLES), host)
            for role, (base, high) in roles.items():
                self.assertEqual((rec[role]["base"], rec[role]["high"]), (base, high), "%s %s" % (host, role))

    def test_each_antigravity_recommendation_is_a_family_that_plan_offers(self):
        data = json.loads((TRACKER / "models" / "antigravity.json").read_text(encoding="utf-8"))
        families = {f["id"] for f in data["families"]}
        by_tier = {}
        for plan in data["plans"]:
            offers = set(plan["offers"])
            self.assertTrue(offers <= families, plan["name"])
            self.assertTrue(offers, plan["name"])
            by_tier.setdefault(plan["tier"], []).append((plan["name"], offers))
        for role, tiers in data["recommend"].items():
            for tier, ids in tiers.items():
                self.assertTrue(ids, "%s %s" % (role, tier))
                for fam in ids:
                    for name, offers in by_tier[tier]:
                        self.assertIn(fam, offers, "%s on %s (%s) is not offered" % (fam, name, role))
        self.assertIn("2 December 2026", data["plans_checked"])
        self.assertIn("https://antigravity.google/docs/models/", data["plans_checked"])
        self.assertIn("https://antigravity.google/docs/plans/", data["plans_checked"])
        # An earlier plan name still selects a plan, and that plan's tier is the one the recommendations use.
        named = {}
        for plan in self.models["antigravity"]["plans"]:
            named[plan["name"].lower()] = plan
            for alias in plan["aliases"]:
                named[alias.lower()] = plan
        self.assertEqual(named["google ai pro"]["tier"], "base")
        self.assertEqual(named["google ai ultra 5x"]["name"], "Google AI Ultra")
        self.assertEqual(named["google ai ultra 20x"]["tier"], "high")
        self.assertNotIn("$", json.dumps(data["plans"]))

    def test_a_malformed_file_offers_nothing(self):
        with tempfile.TemporaryDirectory(prefix="builder-models-") as tmp:
            folder = Path(tmp)
            for host in ("claude", "codex", "antigravity", "grok"):
                shutil.copy(TRACKER / "models" / (host + ".json"), folder / (host + ".json"))
            data = json.loads((folder / "codex.json").read_text(encoding="utf-8"))
            # A recommendation must name a listed family, or the page would mark nothing and hide the mistake.
            data["recommend"]["Helper"]["high"] = ["gpt"]
            (folder / "codex.json").write_text(json.dumps(data), encoding="utf-8")
            old = hs.MODELS_DIR
            hs.MODELS_DIR = folder
            try:
                models = hs.model_lists()
            finally:
                hs.MODELS_DIR = old
        self.assertEqual(models["codex"], {"families": [], "plans": [], "recommend": {}})
        self.assertEqual(len(models["claude"]["families"]), 4)


class TestStoredLines(unittest.TestCase):
    """The page renames a role; the file keeps the key older files and the installer read."""

    def test_the_role_models_line_keeps_the_decision_audit_key(self):
        label, value = hs.assistant_lines("claude", "roles", {"Orchestrator": "fable latest", "Helper": "sonnet latest",
                                                             "Reviewer": "opus latest", "Decision audit": "opus latest"})
        self.assertEqual(label, "Role models")
        self.assertEqual(value, "Claude Code (Orchestrator=fable latest, Helper=sonnet latest, Reviewer=opus latest, Decision audit=opus latest)")
        back = hs.assistant_values("claude", {"Role models": value})["roles"]
        self.assertEqual(back["Decision audit"], "opus latest")

    def test_the_plan_is_written_by_name_and_not_set_as_unknown(self):
        self.assertEqual(hs.assistant_lines("codex", "plan", "Business"), ("Plans", "Codex=Business"))
        self.assertEqual(hs.assistant_lines("grok", "plan", "Premium"), ("Plans", "Grok Build=Premium"))
        self.assertEqual(hs.assistant_lines("antigravity", "plan", "Google AI Ultra"), ("Plans", "Antigravity CLI=Google AI Ultra"))
        self.assertEqual(hs.assistant_lines("claude", "plan", ""), ("Plans", "Claude Code=unknown"))

    def test_the_english_pack_names_the_role_and_has_no_newest_suffix(self):
        ui = (ROOT / "languages" / "interface" / "en.md").read_text(encoding="utf-8").replace("\r\n", "\n")
        words = (ROOT / "languages" / "en.md").read_text(encoding="utf-8").replace("\r\n", "\n")
        self.assertIn("- role decision audit = Decision and lesson audit\n", ui)
        for en in (ui, words):
            self.assertNotIn("(newest)", en)
            for gone in ("other model", "model newest", "model a version", "model follows newest", "model unknown"):
                self.assertNotIn("\n- %s = " % gone, en)


class TestPageChoices(unittest.TestCase):
    """The page's own choice code, run in Node with the real models files."""

    def run_page(self, code):
        if not NODE:
            self.skipTest("Node.js is not installed; the page's settings code runs only in a browser here")
        script = (TEMPLATES / "scripts" / "settings.js").read_text(encoding="utf-8")
        core = re.search(r"/\*prefs-core\*/(.*?)/\*/prefs-core\*/", script, re.S).group(1)
        with tempfile.TemporaryDirectory(prefix="builder-page-") as tmp:
            runner = Path(tmp) / "page.js"
            runner.write_text("var MODELS=%s;\n%s\n%s" % (json.dumps(hs.model_lists()), core, code), encoding="utf-8")
            out = subprocess.run([NODE, str(runner)], capture_output=True, text=True, encoding="utf-8", timeout=60)
        self.assertEqual(out.returncode, 0, out.stderr)
        return json.loads(out.stdout)

    def test_a_value_is_the_own_setting_a_choice_a_family_or_from_the_file(self):
        page = self.run_page("""process.stdout.write(JSON.stringify(["","host default","auto","Opus latest","claude-opus-5-5","gpt-6.2-sol"]
.map(v=>kitModelChoice(v,MODELS.claude))))""")
        self.assertEqual([c["type"] for c in page], ["host", "host", "auto", "family", "file", "file"])
        self.assertEqual(page[3]["id"], "opus")
        # A pinned id or an old name stays as it was written, so the page can show it and never rewrite it.
        self.assertEqual(page[4]["name"], "claude-opus-5-5")

    def test_a_plan_is_not_set_listed_or_from_the_file(self):
        page = self.run_page("""process.stdout.write(JSON.stringify(["","unknown","max 20x","Pro","Ultra lifetime"]
.map(v=>kitPlanChoice(v,MODELS.claude))))""")
        self.assertEqual([(c["type"], c["tier"]) for c in page],
                         [("none", "base"), ("none", "base"), ("plan", "high"), ("plan", "base"), ("file", "base")])
        # Max 20x is the plan's earlier name: it selects Ultra.
        self.assertEqual(page[2]["name"], "Ultra")
        self.assertEqual(page[4]["name"], "Ultra lifetime")

    def test_recommendations_follow_the_plan(self):
        cases = [["claude", "Orchestrator", ""], ["claude", "Helper", "Max"], ["claude", "Helper", "Pro"], ["claude", "Helper", ""],
                 ["claude", "Helper", "Ultra lifetime"], ["claude", "Reviewer", "Free"], ["claude", "Decision audit", "Enterprise"],
                 ["codex", "Helper", "Pro 200"], ["codex", "Helper", "Plus"], ["antigravity", "Helper", "Google AI Ultra 5x"],
                 ["antigravity", "Orchestrator", "Free"], ["grok", "Helper", "Plus"], ["grok", "Helper", "Super"]]
        page = self.run_page("process.stdout.write(JSON.stringify(%s.map(c=>kitRecommended(MODELS[c[0]],c[1],c[2]))))" % json.dumps(cases))
        self.assertEqual(page, [["fable", "opus"], ["opus"], ["sonnet"], ["sonnet"], ["sonnet"], ["opus"], ["opus"],
                                ["sol"], ["terra"], ["hydrogen"], ["hydrogen"], ["composer"], ["grok"]])

    def test_turning_on_sends_the_owners_pick_or_the_recommended_choice(self):
        asks = [{"id": "a1", "target": "/h/.agents/skills/checkpoint/SKILL.md", "choices": ["mine", "kit"], "recommend": "kit"},
                {"id": "a2", "target": "/h/.claude/skills/x/SKILL.md", "choices": ["merge", "kit", "mine"], "recommend": "merge"},
                {"id": "a3", "target": "/h/.claude/skills/y/SKILL.md", "choices": ["mine", "kit"]}]
        page = self.run_page("process.stdout.write(JSON.stringify(kitOnChoices(%s,{a1:'mine',a2:'nonsense'})))" % json.dumps(asks))
        self.assertEqual(page, {asks[0]["target"]: "mine", asks[1]["target"]: "merge", asks[2]["target"]: "mine"})


class TestTurningOnAsks(unittest.TestCase):
    """Turning an assistant on shows the installer's choices in place, in Kit setup's row style, before anything changes."""

    def test_the_panel_shows_the_choices_as_plan_rows_and_turns_on_with_them(self):
        js = (TEMPLATES / "scripts" / "settings.js").read_text(encoding="utf-8")
        panel = re.search(r'if\(P\.mode==="choose"\)\{(.*?)return\}', js, re.S).group(1)
        self.assertIn("planRow(a,P.picked,function(){},true)", panel)
        self.assertIn("enable(r,kitOnChoices(P.asks,P.picked))", panel)
        for key in ("on needs choices", "on choices help", "turn on"):
            self.assertIn('kitT("%s"' % key, panel)
        self.assertIn('asShow(r.key,"choose",{asks:R.asks', js)
        # A choice made here waits for the owner's Turn on; only Kit setup's own plan saves each choice at once.
        self.assertIn("if(local)return;", js)


if __name__ == "__main__":
    unittest.main()
