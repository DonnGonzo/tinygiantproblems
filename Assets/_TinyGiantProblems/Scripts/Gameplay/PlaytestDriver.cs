using System.Collections;
using System.Collections.Generic;
using System.IO;
using UnityEngine;

namespace TinyGiantProblems
{
    // Development only: drives a scripted run through the new loop and saves
    // screenshots plus a pass/fail report to TestResults/playtest. Started by
    // Tiny Giant Problems/Playtest Capture; never present in normal play.
    public sealed class PlaytestDriver : MonoBehaviour
    {
        public string Status = "Not started";
        public System.Action Finished;
        readonly List<string> checks = new List<string>();
        int errors;
        const string Folder = "TestResults/playtest";

        void Check(bool pass, string name) { checks.Add((pass ? "PASS " : "FAIL ") + name); if (!pass) Debug.LogWarning("Playtest check failed: " + name); }
        void OnLog(string message, string stack, LogType type) { if (type == LogType.Exception || type == LogType.Error) { errors++; checks.Add("ERROR " + message.Split('\n')[0]); } }

        public void Run() { StartCoroutine(Drive()); }

        IEnumerator Drive()
        {
            Status = "Running";
            Application.logMessageReceived += OnLog;
            Directory.CreateDirectory(Folder);

            yield return new WaitForSeconds(1.5f);
            var g = Expedition.Instance; var p = g.player;
            var econ = GuildEconomy.Instance; var mess = MessField.Instance;
            Check(econ && mess && DebrisSystem.Instance && HotbarUI.Instance && GuildShopUI.Instance, "Bootstrap installed every system");
            econ.ResetProgress();
            Capture("01-briefing");
            g.Begin(); g.nextReaction = 9999;
            p.automate = true;
            yield return new WaitForSeconds(1.2f);
            Check(mess.Total >= 25, $"Mess spawned on Mossback ({mess.Total} pieces)");
            Check(econ.Inventory.Has(ItemId.Brush) && econ.Inventory.Has(ItemId.Vacuum) && !econ.Owns(ItemId.Sprayer), "Starter kit is brush + vacuum; sprayer must be bought");
            Capture("02-harness-start");
            OverviewShot("03-mossback-back-overview");

            // Junk in the fur: some sticks out of the coat, more hides under mess.
            DebrisPickup stuckJunk = null; int stuckCount = 0;
            foreach (var d in DebrisPickup.All)
            {
                var def = d ? ItemCatalog.Get(d.item) : null;
                if (def == null || !def.IsJunk || !d.GetComponent<SkinPin>()) continue;
                stuckCount++;
                if (!stuckJunk || (d.transform.position - p.transform.position).sqrMagnitude < (stuckJunk.transform.position - p.transform.position).sqrMagnitude) stuckJunk = d;
            }
            int buried = mess.spots.FindAll(sp => sp && ItemCatalog.Get(sp.hiddenFind) is ItemDef hd && hd.IsJunk).Count;
            Check(stuckCount >= 2 && buried >= 3, $"Junk in the fur: {stuckCount} sticking out of the coat (placed {mess.StuckPlaced}), {buried} hidden under mess");
            if (stuckJunk)
            {
                var at = stuckJunk.transform.position; var up = g.creature.transform.up;
                var side = Vector3.ProjectOnPlane(p.transform.position - at, up).normalized;
                Render("12a-junk-in-fur", at + up * 4.5f + side * 5.5f, at);
                stuckJunk.Attract(p.transform, 8);
                float until = Time.time + 3;
                while (stuckJunk && Time.time < until) yield return null;
                yield return new WaitForSeconds(.4f);
                Check(econ.Found.Count >= 1, $"Pulling junk out of the fur records it in the collector's book ({econ.Found.Count})");
                Capture("12b-new-find");
                foreach (var id in JunkCatalog.All) if (econ.Found.Count < 9) econ.Found.Add(id);
                CollectorBookUI.Instance.Open(); yield return null;
                Capture("12c-collector-book");
                CollectorBookUI.Instance.Close();
            }

            // Scrub a grime patch with the brush.
            var grime = Closest(mess, MessKind.Grime, p.transform.position);
            Check(grime, "A grime patch exists");
            if (grime)
            {
                Select(econ, ItemId.Brush);
                // Search for a walkable stance beside the patch. Its own normal
                // can be flat even when the next metre is a steep drop.
                foreach (var patch in mess.spots)
                {
                    if (!patch || patch.kind != MessKind.Grime || patch.normal.y < .8f) continue;
                    var target = patch.transform.position;
                    for (int angle = 0; angle < 360; angle += 45)
                    {
                        var offset = Quaternion.Euler(0, angle, 0) * Vector3.forward * 1.3f;
                        if (!MossbackSurface.Surface(g.creature.transform, target + offset, out var hit)
                            || hit.normal.y < .92f || Mathf.Abs(hit.point.y - target.y) > .6f) continue;
                        p.Warp(hit.point + Vector3.up * .15f);
                        Face(p, -offset);
                        p.pitch = 38;
                        yield return new WaitForSeconds(.35f);
                        if (!p.grounded || Vector3.Distance(p.transform.position, target) > 2.4f) continue;
                        Capture("04-grime-closeup");
                        p.UseOverride = true;
                        yield return new WaitForSeconds(1);
                        Capture("05-brush-scrubbing");
                        yield return new WaitForSeconds(1);
                        p.UseOverride = false;
                        break;
                    }
                    if (mess.ClearedCount > 0) break;
                }
                Check(mess.ClearedCount > 0, "Brushing clears grime");
                Check(mess.ClearedCount >= 1, "Cleared count advances");
                // Chasing a clump in midair can send the test motor over a cliff.
                // Approach its landing point after physics settles.
                float deadline = Time.time + 9;
                bool approached = false;
                while (Time.time < deadline && econ.Inventory.Count(ItemId.MossClump) == 0)
                {
                    foreach (var drop in DebrisPickup.All)
                        if (drop && drop.item == ItemId.MossClump && drop.Settled && !drop.Collecting)
                        {
                            if (!approached)
                            {
                                p.Warp(drop.transform.position + Vector3.up * .3f - Vector3.forward * 1.65f);
                                approached = true;
                            }
                            var delta = drop.transform.position - p.transform.position;
                            delta.y = 0;
                            if (delta.magnitude > .3f) Face(p, delta);
                            p.MoveOverride = delta.magnitude > .6f ? Vector3.forward : Vector3.zero;
                            break;
                        }
                    yield return null;
                }
                p.MoveOverride = Vector3.zero;
                Check(econ.Inventory.Count(ItemId.MossClump) >= 1, "Moss clump debris collected by walking over it");
            }

            // Vacuum a mite.
            var mite = Closest(mess, MessKind.Mite, p.transform.position);
            if (mite)
            {
                Select(econ, ItemId.Vacuum);
                yield return StandAt(p, mite.transform.position, .05f);
                p.UseOverride = true;
                yield return new WaitForSeconds(.7f);
                Capture("06-vacuum-suction");
                float end = Time.time + 15;
                bool blockedStrike = false;
                while (mite && !mite.Cleared && Time.time < end)
                {
                    p.BraceOverride = mite.State == MessSpot.MiteState.Windup;
                    if (p.BraceOverride && p.braced) blockedStrike = true;
                    if (mite.State == MessSpot.MiteState.Escape)
                    {
                        p.MoveOverride = Vector3.zero;
                        p.UseOverride = false;
                        while (mite && mite.State == MessSpot.MiteState.Escape && Time.time < end) yield return null;
                        if (!mite) break;
                        yield return StandAt(p, mite.transform.position, .05f);
                        p.UseOverride = true;
                    }
                    var delta = mite.transform.position - p.transform.position;
                    delta.y = 0;
                    if (delta.magnitude > .3f) Face(p, delta);
                    p.MoveOverride = delta.magnitude > 2 ? Vector3.forward : Vector3.zero;
                    yield return null;
                }
                p.MoveOverride = Vector3.zero;
                p.UseOverride = false;
                p.BraceOverride = false;
                Check(blockedStrike, "Braced during the roaming mite attack");
                Check(econ.Inventory.Count(ItemId.PestJar) >= 1, "Vacuumed mite becomes a bottled Bramblemite");
            }

            // Backpack and shop.
            HotbarUI.Instance.Open();
            yield return null;
            Capture("07-backpack");
            HotbarUI.Instance.Close();
            foreach (var item in ItemCatalog.ShopOrder) econ.Earn(item.price, "Playtest grant");
            GuildShopUI.Instance.Open();
            yield return null; yield return null;
            Capture("08-tool-locker");
            foreach (var d in ItemCatalog.ShopOrder) econ.TryBuy(d);
            yield return null;
            Capture("09-tool-locker-bought");
            GuildShopUI.Instance.Close();
            Check(econ.Owns(ItemId.Sprayer) && econ.Inventory.Has(ItemId.Glider) && econ.Owns(ItemId.BigSack), "Shop purchases land in the bag and upgrades apply");
            Check(econ.Inventory.debrisStackLimit == 32, "Big sack upgrade raises stack size");

            // Each tool's use animation.
            foreach (var id in new[] { ItemId.Brush, ItemId.Vacuum, ItemId.Sprayer, ItemId.Grabber, ItemId.Scanner, ItemId.SnackLauncher, ItemId.RopeLauncher })
            {
                Select(econ, id);
                yield return new WaitForSeconds(.35f);
                p.UseOverride = true;
                yield return new WaitForSeconds(.4f);
                ToolShot("10-tool-" + id);
                p.UseOverride = false;
                yield return new WaitForSeconds(.2f);
            }

            // A shake knocks debris loose.
            int loose = DebrisPickup.All.Count;
            p.Warp(p.checkpoint.position);
            g.Warn();
            yield return new WaitForSeconds(4.3f);
            Check(DebrisPickup.All.Count > loose, "Shake sheds debris");
            // Impact schedules the next random event. Keep the later care pose
            // check independent of the randomly timed sneeze or shake.
            g.nextReaction = 9999;
            yield return new WaitForSeconds(1.5f);
            WideShot("11-debris-on-meadow");

            // Glide down to the yard (no lift any more), sell, then winch back up.
            Select(econ, ItemId.Glider);
            WinchPost post = null;
            foreach (var s in Station.All) if (s is WinchPost w) post = w;
            Check(post, "Winch post exists in the yard");
            if (post)
            {
                p.Warp(post.transform.position + Vector3.up * 14 + Vector3.back * 6);
                yield return new WaitForSeconds(4f);
                Check(p.transform.position.y < g.creature.transform.position.y - 5, "Glider brings the technician down to the meadow");
                Capture("14-salvage-yard");
                // The sell counter is inside the Guild House: walk in through the open door.
                Check(GuildHall.DoorOutside, "Guild House stands in the meadow");
                if (GuildHall.DoorOutside)
                {
                    p.Warp(GuildHall.DoorOutside.position + Vector3.up * .2f);
                    p.yaw = Quaternion.LookRotation(-GuildHall.Root.forward).eulerAngles.y;
                    p.MoveOverride = new Vector3(0, 0, 1);
                    yield return new WaitForSeconds(3.2f);
                    p.MoveOverride = Vector3.zero;
                }
                Check(GuildHall.PlayerInside, "Walking through the open door takes you inside the Guild House");
                SellStation sell = null;
                foreach (var s in Station.All) if (s is SellStation ss) sell = ss;
                if (sell)
                {
                    econ.Inventory.Add(ItemId.Twig, 5);
                    p.Warp(sell.transform.position + (p.transform.position - sell.transform.position).normalized * 2f);
                    yield return new WaitForSeconds(.4f);
                    Capture("15-sell-prompt");
                    int coins = econ.Coins;
                    sell.Interact();
                    yield return new WaitForSeconds(.5f);
                    Check(econ.Coins > coins && econ.Inventory.Count(ItemId.Twig) == 0, "Selling converts salvage to coins");
                    Capture("16-sold");
                }
                Put(p, GuildHall.Root, new Vector3(0, .2f, 5), GuildHall.Root.forward);
                p.MoveOverride = new Vector3(0, 0, 1);
                yield return new WaitForSeconds(3f);
                p.MoveOverride = Vector3.zero;
                Check(!GuildHall.PlayerInside, "Walking back out through the door returns you to the meadow");
                p.Warp(post.transform.position + Vector3.forward * 1.5f);
                yield return new WaitForSeconds(.3f);
                post.Interact();
                yield return new WaitForSeconds(3.2f);
                Check(p.transform.position.y > g.creature.transform.position.y + 20, "Winch post hauls the technician back onto Mossback");
            }

            var rig = p.model.GetComponentInChildren<TechnicianRig>();
            p.Warp(p.checkpoint.position);
            yield return new WaitForSeconds(.5f);
            Face(p, g.creature.transform.forward);
            p.MoveOverride = Vector3.forward;
            yield return new WaitForSeconds(.5f);
            Check(rig.walk > .25f || rig.run > .25f, "Locomotion animation blends in");
            p.MoveOverride = Vector3.zero;
            p.JumpOverride = true;
            yield return new WaitForSeconds(.3f);
            Check(rig.air > .25f, "Airborne animation blends in");
            yield return new WaitForSeconds(1.2f);
            Check(rig && rig.body.sharedMesh.name == "Pip" && rig.bones.Length == 17 && rig.handAnchor.childCount > 0, "Blender skin, skeleton and tool anchor");
            Select(econ, ItemId.Claw);
            var frame = g.creature.transform;
            bool climbed = false;
            for (int z = 0; z <= 12 && !climbed; z += 4)
            {
                var start = frame.TransformPoint(new Vector3(18, 2, z));
                if (!Physics.Raycast(start, -frame.right, out var hit, 60, ~0, QueryTriggerInteraction.Ignore)
                    || !hit.transform.IsChildOf(frame)) continue;
                p.Warp(hit.point + frame.right * .65f - Vector3.up * .8f);
                Face(p, -frame.right);
                p.pitch = 8;
                p.MoveOverride = Vector3.forward;
                float y = p.transform.position.y, until = Time.time + 3;
                var initial = rig.bones[5].localRotation;
                while (Time.time < until)
                {
                    yield return null;
                    if (p.clawing && rig.climb > .7f && p.transform.position.y > y + 1 &&
                        Quaternion.Angle(initial, rig.bones[5].localRotation) > 20)
                    {
                        Capture("17-climbing");
                        climbed = true;
                        break;
                    }
                }
                p.MoveOverride = Vector3.zero;
            }
            Check(climbed, "Claw ascends Mossback with animated arms");
            p.Recover();
            yield return new WaitForSeconds(1);
            foreach (var job in g.jobs)
            {
                Select(econ, ItemCatalog.ForCareTool(job.tool));
                yield return StandAt(p, job.transform.position);
                p.UseOverride = true;
                float until = Time.time + 9;
                while (!job.state.Complete && Time.time < until)
                {
                    if (Vector3.Distance(p.transform.position, job.transform.position) > 3.2f)
                    {
                        p.UseOverride = false;
                        yield return StandAt(p, job.transform.position);
                        p.UseOverride = true;
                    }
                    yield return null;
                }
                p.UseOverride = false;
                Check(job.state.Complete, $"Care {job.title} ({job.state.Progress:F2}, distance {Vector3.Distance(p.transform.position, job.transform.position):F1}, tool {p.selected})");
            }
            var giant = g.creature.GetComponentInChildren<MossbackSkeleton>();
            var skin = System.Array.Find(g.creature.GetComponentsInChildren<SkinnedMeshRenderer>(true), r => r.sharedMesh && r.sharedMesh.name == "Mossback skin");
            var walker = g.creature.GetComponentInChildren<MossbackWalker>();
            Check(skin && skin.sharedMesh.vertexCount > 50000 && skin.bones.Length > 60 && walker && walker.Fur && walker.FurJoints.Length > 30 && walker.EyeL,
                $"Blender Mossback v2 loaded: skin, {(walker && walker.Fur ? walker.Fur.sharedMesh.vertexCount : 0)}-vertex fur, eyes and {(walker ? walker.FurJoints.Length : 0)} fur springs");
            var tail = giant.joints[8].localRotation;
            float swing = 0;
            float observeUntil = Time.time + 2.5f;
            while (Time.time < observeUntil)
            {
                swing = Mathf.Max(swing, Quaternion.Angle(tail, giant.joints[8].localRotation));
                yield return null;
            }
            Check(swing > 10 && giant.bodyCollider.sharedMesh, $"Post-care tail movement ({swing:F1} degrees) and animated collision");
            yield return StandAt(p, g.extraction.position);
            Check(g.Phase == ExpeditionPhase.Extraction && Vector3.Distance(p.transform.position,g.extraction.position)<3.5f, "Reached active extraction beacon");
            g.Finish();
            yield return new WaitForSeconds(.5f);
            Check(g.Phase == ExpeditionPhase.Debrief && MissionManager.Instance.LastResult != null, "Debrief and mission result");
            Capture("18-debrief");
            g.Begin();
            yield return null;
            Check(g.Completed == 0 && g.Phase == ExpeditionPhase.Working && rig.climb < .1f, "Replay clears care and climbing");
            p.automate = false; p.UseOverride = false;
            Check(errors == 0, $"No errors or exceptions logged ({errors})");

            Application.logMessageReceived -= OnLog;
            File.WriteAllLines(Folder + "/report.txt", checks);
            Status = checks.Exists(c => !c.StartsWith("PASS")) ? "FAILED" : "PASSED";
            Debug.Log("Playtest " + Status + "\n" + string.Join("\n", checks));
            Finished?.Invoke();
        }

        // ---- Emotes: every pose, the wheel, cancelling and a crewmate copy ----
        public void RunEmotes() => StartCoroutine(EmoteRoute());

        IEnumerator EmoteRoute()
        {
            Status = "Running"; checks.Clear(); errors = 0;
            Application.logMessageReceived += OnLog;
            Directory.CreateDirectory(Folder);
            var g = Expedition.Instance; var p = g.player;
            g.Begin(); p.automate = true;
            yield return new WaitForSeconds(2);
            var emotes = p.GetComponent<TechnicianEmotes>();
            var rig = p.GetComponentInChildren<TechnicianRig>();
            Check(emotes && rig, "Player has emotes and a rig");
            if (!emotes || !rig) { Finish("emote-report.txt"); yield break; }
            p.MoveOverride = Vector3.zero;
            float wait = 0; while (!p.grounded && wait < 5) { wait += Time.deltaTime; yield return null; }
            var hand = rig.bones[(int)TechnicianRig.Bone.HandR];
            foreach (var id in Emotes.Wheel)
            {
                var restHand = p.model.InverseTransformPoint(hand.position);
                bool played = emotes.Play(id);
                yield return new WaitForSeconds(id == EmoteId.Sit || id == EmoteId.Dance ? 1.4f : .9f);
                var m = p.model;
                Render("emote-" + id.ToString().ToLower(), m.position + m.forward * 3.4f + m.right * 1.1f + Vector3.up * 1.5f, m.position + Vector3.up * .85f);
                float moved = Vector3.Distance(restHand, p.model.InverseTransformPoint(hand.position));
                Check(played && rig.emoteWeight > .8f && moved > .08f, $"{id} plays and moves the body (hand moved {moved:0.00} m)");
                if (id == EmoteId.Dance)
                {
                    yield return new WaitForSeconds(4);
                    Check(emotes.Current == EmoteId.Dance, "Dance keeps looping until you move");
                }
                float dur = Emotes.Duration(id);
                if (dur > 0)
                {
                    yield return new WaitForSeconds(dur);
                    Check(emotes.Current == EmoteId.None, $"{id} ends on its own");
                }
                else
                {
                    p.MoveOverride = Vector3.forward; yield return null; yield return null;
                    p.MoveOverride = Vector3.zero;
                    Check(emotes.Current == EmoteId.None, $"Moving cancels {id}");
                }
                yield return new WaitForSeconds(.6f);
            }
            // The wheel opens and closes.
            var wheel = FindAnyObjectByType<EmoteWheel>();
            Check(wheel, "Emote wheel exists");
            if (wheel)
            {
                wheel.Open(); yield return null;
                Check(GameUI.CapturesInput, "Open wheel holds the mouse");
                Capture("emote-wheel");
                wheel.Close();
                Check(!GameUI.CapturesInput, "Wheel closes");
            }
            // A crewmate copy (no motor) plays emotes too.
            var copy = Instantiate(p.model, g.creature.transform);
            copy.position = p.model.position + p.model.right * 2.2f;
            var copyRig = copy.GetComponentInChildren<TechnicianRig>(); copyRig.motor = null;
            copyRig.emote = EmoteId.Cheer; copyRig.emoteStart = Time.time; EmoteBubble.Show(copy, Emotes.Bubble(EmoteId.Cheer));
            emotes.Play(EmoteId.Wave);
            yield return new WaitForSeconds(.8f);
            Check(copyRig.emoteWeight > .8f, "A crewmate copy plays emotes");
            { var m = p.model; Render("emote-crew", m.position + m.forward * 4.5f + m.right * 2.2f + Vector3.up * 1.6f, m.position + m.right * 1.1f + Vector3.up * .9f); }
            Destroy(copy.gameObject);
            p.automate = false;
            Finish("emote-report.txt");
        }

        // ---- Bath Day: the whole set piece, driven like a player would ----
        public void RunBath() => StartCoroutine(BathRoute());

        IEnumerator BathRoute()
        {
            Status = "Running"; checks.Clear(); errors = 0;
            Application.logMessageReceived += OnLog;
            Directory.CreateDirectory(Folder);
            var g = Expedition.Instance; var p = g.player; var econ = GuildEconomy.Instance; var missions = MissionManager.Instance;
            var lake = BathLake.Instance; var bath = BathDay.Instance; var frame = g.creature;
            econ.ResetProgress();
            var def = MissionCatalog.Instance.Get(BathDay.MissionId);
            Check(def != null, "Bath Day mission is on the board");
            Check(lake && lake.Jetty && CreatureFrame.GroundAt(lake.Centre) < lake.WaterY - 9, $"Lake carved into the meadow (bed {(lake ? CreatureFrame.GroundAt(lake.Centre) : 0):0.0}, water {(lake ? lake.WaterY : 0):0.0})");
            if (def == null || !lake || !bath) { Finish("bath-report.txt"); yield break; }
            missions.ForceSelect(def);
            g.Begin(); p.automate = true;
            yield return new WaitForSeconds(1);
            Check(bath.stage == BathDay.Stage.Lead && econ.Inventory.Has(ItemId.CabbageBalloon), "Bath Day starts at Lead with the Cabbage Balloon in the bag");
            var c = lake.Centre; var toLake = c - frame.GroundPosition; toLake.y = 0;
            Render("20-bath-lake", c - toLake.normalized * 150 + Vector3.up * 70, c);

            // Lead him with the balloon: look at the middle of the lake and hold USE.
            Select(econ, ItemId.CabbageBalloon);
            void LookAt(Vector3 target) { var d = target - p.transform.position; p.yaw = Mathf.Atan2(d.x, d.z) * Mathf.Rad2Deg; p.pitch = 12; }
            // He follows where you look, even straight behind him.
            {
                Select(econ, ItemId.CabbageBalloon);
                var behind = frame.GroundPosition - frame.Forward * 200;
                float yaw0 = Mathf.Atan2(frame.Forward.x, frame.Forward.z) * Mathf.Rad2Deg;
                float t0 = Time.time;
                while (Time.time < t0 + 30) { var d = behind - p.transform.position; p.yaw = Mathf.Atan2(d.x, d.z) * Mathf.Rad2Deg; p.pitch = 12; p.UseOverride = true; yield return null; }
                float turned = Mathf.Abs(Mathf.DeltaAngle(yaw0, Mathf.Atan2(frame.Forward.x, frame.Forward.z) * Mathf.Rad2Deg));
                Check(turned > 120, $"Pointing the balloon behind him turns him round ({turned:0} degrees in 30 s)");
            }
            float start = frame.Distance; float until = Time.time + 120; bool shot = false;
            while (bath.stage == BathDay.Stage.Lead && Time.time < until)
            {
                LookAt(c); p.UseOverride = true;
                if (!shot && Time.time > until - 80) { yield return new WaitForSeconds(4); shot = true; ToolShot("21-balloon-lead"); Side("21b-balloon-front", 35, 95, 30); }
                yield return null;
            }
            Check(bath.stage == BathDay.Stage.Wade, $"The cabbage balloon leads him to the lake (stage {bath.stage}, walked {frame.Distance - start:0} m)");

            // Coax him in: lure until he panics a bit, brush him calm, repeat. Shoo ducks.
            until = Time.time + 150; bool duckShot = false, wadeShot = false; float minU = 9;
            while (bath.stage == BathDay.Stage.Wade && Time.time < until)
            {
                var ducks = FindObjectsByType<BathDuck>(FindObjectsSortMode.None);
                foreach (var d in ducks)
                {
                    if (d.Gone) continue;
                    if (!duckShot && (d.transform.position - frame.transform.position).sqrMagnitude < 200 * 200 && d.Landed && Time.time - lastDuckLand(d) > 0) { duckShot = true; var at = d.transform.position; Render("23-duck-on-back", at + frame.transform.right * 4 + Vector3.up * 2.5f, at + Vector3.up * .4f); }
                    if (duckShot) d.Shoo();
                }
                if (bath.Panic > 62 || bath.Bolting)
                {
                    Select(econ, ItemId.Brush); p.UseOverride = true;
                    while ((bath.Panic > 15 || bath.Bolting) && Time.time < until) { yield return null; }
                    Check(bath.Brushing || bath.Panic <= 15, $"Brushing his back calms him (panic {bath.Panic:0})");
                    Select(econ, ItemId.CabbageBalloon);
                }
                LookAt(c); p.UseOverride = true;
                minU = Mathf.Min(minU, lake.U(frame.GroundPosition));
                if (!wadeShot && lake.U(frame.GroundPosition) < .7f) { wadeShot = true; Side("22-wading-in", -60, 120, 25); }
                yield return null;
            }
            Check(bath.stage == BathDay.Stage.Soak, $"Coaxed into the deep water (stage {bath.stage}, closest u {minU:0.00}, panic {bath.Panic:0}, bolted {bath.Bolted})");
            p.UseOverride = false;
            yield return new WaitForSeconds(2.5f);
            Side("24-soak", -70, 120, 22);
            Render("24b-soak-top", frame.GroundPosition + Vector3.up * 160 - frame.Forward * 60, frame.GroundPosition);
            Check(lake.transform.position == Vector3.zero && lake.U(frame.GroundPosition) < .5f, $"The lake stays put while he soaks in the middle of it (u {lake.U(frame.GroundPosition):0.00})");

            // Soak, brushing him the whole time.
            Select(econ, ItemId.Brush); p.UseOverride = true;
            Time.timeScale = 2;
            until = Time.time + 60;
            while (bath.stage == BathDay.Stage.Soak && Time.time < until)
            {
                foreach (var d in FindObjectsByType<BathDuck>(FindObjectsSortMode.None)) if (!d.Gone) d.Shoo();
                yield return null;
            }
            Time.timeScale = 1;
            p.UseOverride = false;
            Check(bath.stage == BathDay.Stage.WadeOut || bath.stage == BathDay.Stage.Shake, $"He soaks until clean, then wades out (stage {bath.stage}, wet {bath.Wet:0.00})");

            // The big wet shake.
            int launches = p.launches;
            until = Time.time + 60;
            bool sprayShot = false;
            while ((bath.stage == BathDay.Stage.WadeOut || bath.stage == BathDay.Stage.Shake) && Time.time < until)
            {
                if (!sprayShot && bath.stage == BathDay.Stage.Shake && g.WarningRemaining <= 0 && p.launches > launches)
                {
                    sprayShot = true; yield return new WaitForSeconds(.35f);
                    Side("25-big-wet-shake", 180, 130, 30);
                }
                yield return null;
            }
            Check(p.launches > launches, "The big wet shake throws you off even if you hold on");
            Check(bath.stage == BathDay.Stage.Climb, $"Survived the shake and landed (stage {bath.stage}, splashdown {bath.SplashedDown})");
            yield return new WaitForSeconds(1.5f);
            Side("26-poofy", 150, 120, 25);
            if (p.swimming) Capture("27-swimming");

            // Back aboard with the safety winch, then he wanders home.
            p.Recover();
            yield return new WaitForSeconds(1.5f);
            Check(bath.stage == BathDay.Stage.Done && missions.MainComplete, $"Back aboard: every Bath Day objective done (stage {bath.stage}, main {missions.MainComplete})");
            yield return new WaitForSeconds(6);
            Check(frame.Pace > .5f && !frame.Lure.HasValue, "After his bath he walks home to his loop");
            p.automate = false;
            Finish("bath-report.txt");
        }
        static float lastDuckLand(BathDuck d) => 0;
        // A wide shot of Mossback: yaw is measured from his heading, distance and height in metres.
        void Side(string name, float yaw, float distance, float height)
        {
            var f = Expedition.Instance.creature;
            var centre = f.GroundPosition + Vector3.up * 22;
            var dir = Quaternion.Euler(0, yaw, 0) * f.Forward;
            Render(name, centre + dir * distance + Vector3.up * height, centre);
        }

        void Finish(string file)
        {
            Time.timeScale = 1;
            Check(errors == 0, $"No errors or exceptions logged ({errors})");
            Application.logMessageReceived -= OnLog;
            File.WriteAllLines(Folder + "/" + file, checks);
            Status = checks.Exists(x => !x.StartsWith("PASS")) ? "FAILED" : "PASSED";
            Finished?.Invoke();
        }

        // ---- Guild Hall routes: every traversal path in Docs/GuildHouse-Layout.md ----
        public void RunHall() => StartCoroutine(HallRoutes());

        IEnumerator HallRoutes()
        {
            Status = "Running"; checks.Clear(); errors = 0;
            Application.logMessageReceived += OnLog;
            Directory.CreateDirectory(Folder);
            var g = Expedition.Instance; var p = g.player; var econ = GuildEconomy.Instance; var r = GuildHall.Root;
            // Start from a fresh bag so the trinkets always have room (the capture
            // restores the player's real progress afterwards).
            econ.ResetProgress();
            if (!g.IsPlaying) g.Begin();
            g.nextReaction = 9999; p.automate = true;
            var savedInventory = JsonUtility.ToJson(econ.Inventory);
            foreach (var id in new[] { ItemId.Claw, ItemId.Glider }) if (!econ.Inventory.Has(id)) econ.Inventory.Add(id, 1);
            yield return new WaitForSeconds(.5f);
            float Y() => r.InverseTransformPoint(p.transform.position).y;
            Vector3 Local() => r.InverseTransformPoint(p.transform.position);

            int finds = 0; foreach (var d in DebrisPickup.All) if (d && (d.item == ItemId.ShinyPebble || d.item == ItemId.GuildBadge) && r.InverseTransformPoint(d.transform.position).sqrMagnitude < 20 * 20) finds++;
            Check(finds >= 3, $"Three hidden trinkets wait in the hall ({finds})");

            // Walk in through the front door.
            p.Warp(GuildHall.DoorOutside.position + Vector3.up * .3f); Face(p, -r.forward);
            p.MoveOverride = Vector3.forward; yield return new WaitForSeconds(3.2f); p.MoveOverride = Vector3.zero;
            Check(GuildHall.PlayerInside && Y() > -.2f, $"Front steps and door lead inside (local {Local()})");

            // Stations answer from where you stand in front of them.
            Check(Station.Nearest(r.TransformPoint(new Vector3(-7.3f, .5f, 0))) is ToolLocker, "Tool Locker is reachable");
            Check(Station.Nearest(r.TransformPoint(new Vector3(7.3f, .5f, 0))) is SellStation, "Sell counter is reachable");
            Check(Station.Nearest(r.TransformPoint(new Vector3(-5f, .5f, -3.6f))) is Wardrobe, "Wardrobe is reachable");
            Check(Station.Nearest(r.TransformPoint(new Vector3(8.2f, .5f, -5.3f))) is CurioCabinet, "Curio cabinet is reachable");
            foreach (var id in JunkCatalog.All) if (econ.Found.Count < 14) econ.Found.Add(id);
            yield return new WaitForSeconds(.3f);
            var cabinet = FindFirstObjectByType<CurioCabinet>();
            if (cabinet)
            {
                var ct = cabinet.transform;
                Render("hall-00-curio-cabinet", ct.position + ct.forward * 4.6f + ct.right * 1.2f + Vector3.up * 2.1f, ct.position + Vector3.up * 1.7f);
            }

            // Stairs up to the right gallery.
            Put(p, r, new Vector3(1.9f, .2f, 6.5f), r.right);
            p.MoveOverride = Vector3.forward; yield return new WaitForSeconds(2.6f); p.MoveOverride = Vector3.zero; yield return new WaitForSeconds(.3f);
            Check(Y() > 3.8f, $"Stairs lead up to the gallery (y {Y():0.00})");
            Capture("hall-01-stairs-top");

            // Crate climb: barrel 1.0, crate 2.0, bookcase 3.0, gallery 4.0.
            Put(p, r, new Vector3(-2.4f, .2f, 4.9f), -r.right);
            yield return Hop(p, r, new Vector3(-4f, 1f, 4.9f));
            Check(Mathf.Abs(Y() - 1f) < .25f, $"Jump onto the barrel (y {Y():0.00})");
            yield return Hop(p, r, new Vector3(-5.4f, 2f, 5.8f));
            Check(Mathf.Abs(Y() - 2f) < .25f, $"Jump onto the crate (y {Y():0.00})");
            yield return Hop(p, r, new Vector3(-6.8f, 3f, 5.1f));
            Check(Mathf.Abs(Y() - 3f) < .25f, $"Jump onto the bookcase (y {Y():0.00})");
            yield return Hop(p, r, new Vector3(-8.8f, 4f, 5.2f));
            Check(Mathf.Abs(Y() - 4f) < .25f, $"Jump onto the left gallery (y {Y():0.00})");
            Capture("hall-02-crate-climb");

            // Shelf tower from the back gallery up to the high beam.
            Put(p, r, new Vector3(6.5f, 4.2f, -6.2f), r.forward);
            yield return new WaitForSeconds(.3f);
            var tower = new[] { new Vector3(6.5f, 4.9f, -3.8f), new Vector3(4.9f, 5.8f, -3.8f), new Vector3(4.9f, 6.7f, -2.4f), new Vector3(6.5f, 7.6f, -1.05f), new Vector3(6.5f, 8f, 0) };
            for (int i = 0; i < tower.Length; i++)
            {
                yield return Hop(p, r, tower[i]);
                Check(Mathf.Abs(Y() - tower[i].y) < .25f, $"Shelf tower step {i + 1} (y {Y():0.00}, want {tower[i].y})");
            }
            Capture("hall-03-shelf-tower");
            // Walk the high beam out of the gable door onto the balcony and grab the badge.
            int badges = econ.Inventory.Count(ItemId.GuildBadge);
            Face(p, r.right); p.MoveOverride = Vector3.forward;
            float walk = Time.time;
            while (Time.time - walk < 4f && Local().x < GuildHall.HalfX + 1.4f) yield return null;
            p.MoveOverride = Vector3.zero; yield return new WaitForSeconds(.8f);
            Check(Local().x > GuildHall.HalfX && Mathf.Abs(Y() - 8f) < .3f, $"High beam leads out to the gable balcony ({Local()})");
            Check(econ.Inventory.Count(ItemId.GuildBadge) > badges, $"Guild badge on the balcony can be picked up (room {econ.Inventory.RoomFor(ItemId.GuildBadge)})");
            Capture("hall-04-balcony");
            // Glide off the open end.
            Select(econ, ItemId.Glider);
            yield return new WaitForSeconds(.2f);
            bool glided = false; float t0 = Time.time;
            p.MoveOverride = Vector3.forward;
            var abilities = p.GetComponent<ToolAbilities>();
            while (Time.time - t0 < 5f) { if (abilities && abilities.Gliding) glided = true; yield return null; }
            p.MoveOverride = Vector3.zero;
            Check(glided, "Glider works off the balcony");

            // Claw climb straight up the wall to the loft.
            Select(econ, ItemId.Claw);
            Put(p, r, new Vector3(0, .2f, 3.0f), -r.forward);
            yield return new WaitForSeconds(.3f);
            p.MoveOverride = Vector3.forward; t0 = Time.time; float best = 0;
            while (Time.time - t0 < 14f && Y() < 7.9f) { best = Mathf.Max(best, Y()); yield return null; }
            yield return new WaitForSeconds(1.2f);
            p.MoveOverride = Vector3.zero; yield return new WaitForSeconds(.5f);
            Check(Y() > 7.8f && Local().z < 1.5f, $"Claw climbs the wall and tops out on the loft (y {Y():0.00}, best {best:0.0}, local {Local()})");
            Capture("hall-05-claw-top");

            // Hidden spots: under the stairs and behind the wardrobe.
            int pebbles = econ.Inventory.Count(ItemId.ShinyPebble);
            Put(p, r, new Vector3(6.8f, .2f, 4.0f), r.forward);
            p.MoveOverride = Vector3.forward; yield return new WaitForSeconds(1.3f); p.MoveOverride = Vector3.zero; yield return new WaitForSeconds(.6f);
            Check(econ.Inventory.Count(ItemId.ShinyPebble) > pebbles, $"Pebble under the stairs can be reached ({Local()})");
            pebbles = econ.Inventory.Count(ItemId.ShinyPebble);
            Put(p, r, new Vector3(-6.55f, .2f, -4.4f), -r.forward);
            p.MoveOverride = Vector3.forward; yield return new WaitForSeconds(.9f); p.MoveOverride = Vector3.zero;
            Face(p, r.right); p.MoveOverride = Vector3.forward; yield return new WaitForSeconds(.9f); p.MoveOverride = Vector3.zero; yield return new WaitForSeconds(.6f);
            Check(econ.Inventory.Count(ItemId.ShinyPebble) > pebbles, $"Pebble behind the wardrobe can be reached ({Local()})");

            p.automate = false;
            var back = JsonUtility.FromJson<Inventory>(savedInventory); back.Sanitize(); econ.Inventory.slots = back.slots;
            Check(errors == 0, $"No errors or exceptions logged ({errors})");
            Application.logMessageReceived -= OnLog;
            File.WriteAllLines(Folder + "/hall-report.txt", checks);
            Status = checks.Exists(c => !c.StartsWith("PASS")) ? "FAILED" : "PASSED";
            Finished?.Invoke();
        }

        static void Face(TechnicianMotor p, Vector3 dir)
        {
            dir.y = 0; p.yaw = Quaternion.LookRotation(dir).eulerAngles.y;
            p.model.rotation = Quaternion.LookRotation(dir.normalized);
        }

        static void Put(TechnicianMotor p, Transform r, Vector3 local, Vector3 facing)
        {
            p.Warp(r.TransformPoint(local)); p.MoveOverride = Vector3.zero; Face(p, facing);
        }

        // Face the target, jump while running at it, stop once over it.
        static IEnumerator Hop(TechnicianMotor p, Transform r, Vector3 targetLocal)
        {
            var target = r.TransformPoint(targetLocal);
            var flat = target - p.transform.position; flat.y = 0;
            Face(p, flat);
            yield return new WaitForSeconds(.15f);
            p.MoveOverride = Vector3.forward; p.JumpOverride = true;
            float t0 = Time.time;
            while (Time.time - t0 < 1.4f)
            {
                flat = target - p.transform.position; flat.y = 0;
                if (flat.magnitude < .35f) break;
                if (Time.time - t0 > .1f) Face(p, flat);
                yield return null;
            }
            p.MoveOverride = Vector3.zero;
            yield return new WaitForSeconds(.7f);
        }

        static MessSpot Closest(MessField f, MessKind kind, Vector3 from)
        {
            MessSpot best = null; float d = float.MaxValue;
            foreach (var s in f.spots) if (s && !s.Cleared && s.kind == kind) { var dd = (s.transform.position - from).magnitude + 200 * (1 - s.normal.y); if (dd < d) { d = dd; best = s; } }
            return best;
        }

        static void Select(GuildEconomy e, ItemId id)
        {
            for (int i = 0; i < Inventory.Size; i++)
                if (e.Inventory.slots[i].id == id)
                {
                    if (i >= Inventory.HotbarSize) { e.Inventory.MoveOrSwap(i, 8); i = 8; }
                    e.Inventory.Select(i); return;
                }
        }

        IEnumerator StandAt(TechnicianMotor p, Vector3 target, float settle = .6f)
        {
            var frame = Expedition.Instance.creature.transform;

            var stand = target - frame.forward * 1.1f;
            if (MossbackSurface.Surface(frame, stand, out var ground)) stand = ground.point;
            var dir = target - stand; dir.y = 0;
            p.Warp(stand + Vector3.up * .18f);
            Face(p, dir);
            p.pitch = 30;
            p.model.rotation = Quaternion.LookRotation(dir.sqrMagnitude > .01f ? dir.normalized : frame.forward);
            yield return new WaitForSeconds(settle);
        }

        // ---- capture helpers: overlay canvases are rendered through the camera ----
        void Capture(string name) => Render(name, null, null);
        void OverviewShot(string name)
        {
            var f = Expedition.Instance.creature.transform;
            Render(name, f.TransformPoint(new Vector3(0, 26, -22)), f.TransformPoint(new Vector3(0, 11, 4)));
        }
        void WideShot(string name)
        {
            var f = Expedition.Instance.creature.transform;
            Render(name, f.TransformPoint(new Vector3(-26, 8, -22)), f.TransformPoint(new Vector3(-8, -3, 2)));
        }
        void ToolShot(string name)
        {
            var p = Expedition.Instance.player;
            var fwd = p.model.forward;
            Render(name, p.transform.position + fwd * 2.4f + p.model.right * 1.2f + Vector3.up * 1.6f, p.transform.position + Vector3.up * 1f + fwd * .4f);
        }

        void Render(string name, Vector3? eye, Vector3? lookAt)
        {
            var cam = Camera.main; if (!cam) return;
            var oldPos = cam.transform.position; var oldRot = cam.transform.rotation;
            if (eye.HasValue) { cam.transform.position = eye.Value; cam.transform.LookAt(lookAt.Value); }
            var canvases = FindObjectsByType<Canvas>(FindObjectsSortMode.None);
            var modes = new List<(Canvas, RenderMode, Camera, float)>();
            foreach (var c in canvases)
            {
                if (!c.isRootCanvas || c.renderMode != RenderMode.ScreenSpaceOverlay) continue;
                modes.Add((c, c.renderMode, c.worldCamera, c.planeDistance));
                c.renderMode = RenderMode.ScreenSpaceCamera; c.worldCamera = cam; c.planeDistance = cam.nearClipPlane + .05f + c.sortingOrder * .001f;
            }
            EmoteBubble.FaceAll(cam);
            Canvas.ForceUpdateCanvases();
            var rt = new RenderTexture(1600, 900, 24);
            var prev = RenderTexture.active; var prevTarget = cam.targetTexture;
            cam.targetTexture = rt; cam.Render();
            RenderTexture.active = rt;
            var tex = new Texture2D(1600, 900, TextureFormat.RGB24, false);
            tex.ReadPixels(new Rect(0, 0, 1600, 900), 0, 0); tex.Apply();
            File.WriteAllBytes($"{Folder}/{name}.png", tex.EncodeToPNG());
            RenderTexture.active = prev; cam.targetTexture = prevTarget;
            Destroy(tex); rt.Release(); Destroy(rt);
            foreach (var m in modes) { m.Item1.renderMode = m.Item2; m.Item1.worldCamera = m.Item3; m.Item1.planeDistance = m.Item4; }
            cam.transform.SetPositionAndRotation(oldPos, oldRot);
        }
    }
}
