using System.Collections.Generic;
using UnityEngine;

namespace TinyGiantProblems
{
    // Junk in the fur: everything the meadow has lost in Mossback's coat.
    // Models come from Tools/blender/junk.py (Resources/JunkArt/Junk.fbx).
    public static class JunkCatalog
    {
        public delegate void Add(ItemId id, string key, string name, string blurb, Rarity rarity, int value, Color color, float size);
        static readonly List<ItemId> all = new List<ItemId>();
        // Touching the item catalogue first makes sure it has registered the junk.
        public static List<ItemId> All { get { ItemCatalog.Get(ItemId.None); return all; } }

        public static void Register(Add add)
        {
            void J(ItemId id, string key, string name, string blurb, Rarity r, int value, Color color, float size)
            {
                add(id, key, name, blurb, r, value, color, size); all.Add(id);
            }
            var c = Rarity.Common; var u = Rarity.Uncommon; var r = Rarity.Rare; var l = Rarity.Legendary;
            J(ItemId.LoneSock, "Sock", "Lone Sock", "Its partner is still in there somewhere. Probably.", c, 12, new Color(.94f, .89f, .77f), .55f);
            J(ItemId.RubberDuck, "RubberDuck", "Rubber Duck", "Squeaks every time Mossback breathes in. Nobody admits bringing it.", c, 14, new Color(1, .82f, .25f), .5f);
            J(ItemId.BentSpoon, "BentSpoon", "Bent Spoon", "Someone tried to scratch Mossback with this. The spoon lost.", c, 10, new Color(.79f, .81f, .83f), .55f);
            J(ItemId.HalfSandwich, "Sandwich", "Half a Sandwich", "Cheese and pickle. Mostly pickle now. Mossback has had the other half.", c, 8, new Color(.89f, .7f, .42f), .5f);
            J(ItemId.HikerBoot, "HikerBoot", "Hiker's Boot", "Left foot, size nine. Its owner hopped home with a great story.", c, 15, new Color(.42f, .25f, .15f), .6f);
            J(ItemId.TangledKite, "Kite", "Tangled Kite", "Flew a little too close to Mossback's ear and lost the argument.", c, 16, new Color(.88f, .27f, .23f), .75f);
            J(ItemId.ToyBoat, "ToyBoat", "Toy Sailboat", "Mossback sat down in a pond once. The pond did not win.", c, 15, new Color(.76f, .32f, .18f), .6f);
            J(ItemId.ChippedTeacup, "Teacup", "Chipped Teacup", "Still a little bit warm. Best not to think about why.", c, 13, new Color(.97f, .96f, .95f), .45f);
            J(ItemId.CamperTent, "Tent", "Tiny Camper's Tent", "Pitched here because it \"looked like a lovely meadow\". Review: five stars, very itchy.", u, 38, new Color(.93f, .54f, .18f), .8f);
            J(ItemId.MessageBottle, "BottleMessage", "Message in a Bottle", "It reads: \"If found, please return Mossback to the lake. Signed, the lake.\"", u, 42, new Color(.44f, .71f, .6f), .6f);
            J(ItemId.GardenGnome, "Gnome", "Garden Gnome", "Smiling. Always smiling. Even upside down in the fur for three weeks.", u, 40, new Color(.23f, .39f, .71f), .6f);
            J(ItemId.BrassTrumpet, "Trumpet", "Brass Trumpet", "Explains the honking last Tuesday. Mossback was not honking.", u, 45, new Color(.9f, .71f, .29f), .6f);
            J(ItemId.InsideOutUmbrella, "Umbrella", "Inside-Out Umbrella", "Mossback sneezed. The umbrella has opinions about that now.", u, 34, new Color(.89f, .42f, .63f), .8f);
            J(ItemId.BirthdayCake, "Cake", "Birthday Cake", "Three candles, zero guests. Somebody's party went for a walk.", u, 36, new Color(.91f, .54f, .68f), .6f);
            J(ItemId.Fishbowl, "Fishbowl", "Goldfish Bowl", "Gerald is fine. Gerald has seen things. Please don't ask Gerald.", u, 48, new Color(.5f, .78f, .91f), .6f);
            J(ItemId.AlarmClock, "AlarmClock", "Ringing Alarm Clock", "Set for 5 a.m., every day, deep in the fur. Explains a lot about Mossback's mood.", u, 40, new Color(.81f, .24f, .21f), .5f);
            J(ItemId.TinyCrown, "Crown", "Tiny Royal Crown", "The Duke of Thimbleford has been looking everywhere for this.", r, 110, new Color(.95f, .77f, .24f), .5f);
            J(ItemId.Telescope, "Telescope", "Explorer's Telescope", "Its owner claimed to have found a new green mountain. Then it blinked.", r, 95, new Color(.73f, .54f, .24f), .75f);
            J(ItemId.TreasureMap, "TreasureMap", "Treasure Map", "X marks the spot. The spot is Mossback's left armpit.", r, 120, new Color(.91f, .84f, .65f), .65f);
            J(ItemId.SnowGlobe, "SnowGlobe", "Snow Globe", "Inside: a tiny Mossback, with an even tinier snow globe on its back.", r, 90, new Color(.75f, .89f, .95f), .5f);
            J(ItemId.GoldenToothbrush, "Toothbrush", "Golden Toothbrush", "Mossback's dentist sends regards. And an invoice.", r, 100, new Color(.95f, .77f, .24f), .7f);
            J(ItemId.Trophy, "Trophy", "\"World's Best Giant\" Trophy", "Engraved to Mossback. Nobody admits to buying it. Everyone is proud.", l, 260, new Color(.95f, .77f, .24f), .6f);
            J(ItemId.SpeckledEgg, "SpeckledEgg", "Mysterious Speckled Egg", "Warm. Wobbly. Definitely not ours. Sell it before it hatches.", l, 280, new Color(.95f, .91f, .82f), .6f);
            J(ItemId.OilLamp, "OilLamp", "Rusty Oil Lamp", "Rubbing it only makes Mossback sneeze. Very disappointing wishes.", l, 240, new Color(.73f, .54f, .24f), .55f);
        }

        public static readonly Color[] RarityColors =
        {
            new Color(.82f, .86f, .8f), new Color(.45f, .85f, .55f), new Color(.45f, .7f, 1f), new Color(1f, .7f, .25f),
        };
        public static string RarityName(Rarity r) => r == Rarity.Legendary ? "LEGENDARY" : r.ToString().ToUpper();
        public static string RarityHex(Rarity r) => ColorUtility.ToHtmlStringRGB(RarityColors[(int)r]);

        static readonly float[] Weights = { 62, 27, 9, 2 };

        // A random find, weighted by rarity. Not-yet-found items are a little more likely.
        public static ItemId Roll(System.Random rng, ICollection<ItemId> found = null)
        {
            float total = 0;
            foreach (var id in All) total += Weight(id, found);
            float pick = (float)rng.NextDouble() * total;
            foreach (var id in All)
            {
                pick -= Weight(id, found);
                if (pick <= 0) return id;
            }
            return All[All.Count - 1];
        }

        static float Weight(ItemId id, ICollection<ItemId> found)
        {
            var d = ItemCatalog.Get(id);
            int tier = d != null ? (int)d.rarity : 0;
            float count = 0;
            foreach (var o in All) { var od = ItemCatalog.Get(o); if (od != null && (int)od.rarity == tier) count++; }
            float w = Weights[tier] / Mathf.Max(1, count);
            return found != null && !found.Contains(id) ? w * 1.6f : w;
        }
    }

    // Builds a junk model from Resources/JunkArt/Junk.fbx (one object per part,
    // colour coded in its name like the Guild House).
    public static class JunkArt
    {
        static GameObject library;
        static bool searched;
        static readonly Dictionary<string, List<Transform>> parts = new Dictionary<string, List<Transform>>();

        static List<Transform> Parts(string key)
        {
            if (!searched) { library = Resources.Load<GameObject>("JunkArt/Junk"); searched = true; }
            if (!library) return null;
            if (parts.TryGetValue(key, out var list)) return list;
            list = new List<Transform>();
            string prefix = "Junk_" + key + "__";
            foreach (Transform t in library.GetComponentsInChildren<Transform>(true))
                if (t.name.StartsWith(prefix) && t.GetComponent<MeshFilter>()) list.Add(t);
            parts[key] = list;
            return list;
        }

        // Authored about 1 m across, standing on its pivot.
        public static GameObject Build(ItemDef def, Transform parent, float worldSize)
        {
            var list = Parts(def.junk);
            if (list == null || list.Count == 0) return null;
            var root = new GameObject(def.name);
            root.transform.SetParent(parent, false);
            float s = worldSize / (parent ? Mathf.Max(.0001f, parent.lossyScale.x) : 1);
            root.transform.localScale = Vector3.one * s;
            foreach (var p in list)
            {
                var go = new GameObject(p.name);
                go.transform.SetParent(root.transform, false);
                go.transform.localPosition = library.transform.InverseTransformPoint(p.position);
                go.transform.localRotation = Quaternion.Inverse(library.transform.rotation) * p.rotation;
                go.transform.localScale = p.lossyScale;
                go.AddComponent<MeshFilter>().sharedMesh = p.GetComponent<MeshFilter>().sharedMesh;
                go.AddComponent<MeshRenderer>().sharedMaterial = GameArt.ColoredByName(p.name);
            }
            return root;
        }
    }
}
