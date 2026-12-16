using System.Collections.Generic;
using TMPro;
using UnityEngine;
using UnityEngine.UI;

namespace TinyGiantProblems
{
    // The collector's book (J): every piece of junk ever pulled out of
    // Mossback's coat, plus the "new find" card that pops up when one turns up.
    public sealed class CollectorBookUI : MonoBehaviour, GameUI.IWindow
    {
        public static CollectorBookUI Instance { get; private set; }
        public bool IsOpen => window && window.activeSelf;
        GameObject window;
        TextMeshProUGUI count, footer;
        float openedAt;
        sealed class Card { public ItemDef def; public Image back, picture, stripe; public TextMeshProUGUI name, blurb, tag; }
        readonly List<Card> cards = new List<Card>();

        // New find card
        RectTransform popup;
        Image popupStripe, popupPicture;
        TextMeshProUGUI popupHead, popupName, popupBlurb, popupCount;
        readonly Queue<(ItemDef def, bool first)> pending = new Queue<(ItemDef, bool)>();
        float popupTime = -1;
        const float PopupSeconds = 4.6f;

        void Awake() { Instance = this; GameUI.Register(this); }
        void OnDestroy()
        {
            GameUI.Unregister(this);
            if (GuildEconomy.Instance) GuildEconomy.Instance.JunkFound -= OnFound;
            if (Instance == this) Instance = null;
        }

        void Start()
        {
            var root = UIKit.MakeCanvas("Collector's book UI", 22, out _);
            root.SetParent(transform, false);
            BuildBook(root);
            BuildPopup(root);
            if (GuildEconomy.Instance) GuildEconomy.Instance.JunkFound += OnFound;
        }

        void BuildBook(RectTransform root)
        {
            var panel = UIKit.Panel(root, "Book window", new Vector2(.5f, .5f), Vector2.zero, new Vector2(1320, 740), UIKit.Ink, true);
            window = panel.gameObject;
            var t = panel.transform;
            UIKit.Label(t, "SMALL WORKS GUILD  /  COLLECTOR'S BOOK", 15, UIKit.Gold, new Vector2(0, 1), new Vector2(34, -24), new Vector2(600, 24));
            UIKit.Label(t, "Junk in the Fur", 34, UIKit.Cream, new Vector2(0, 1), new Vector2(34, -50), new Vector2(600, 46));
            count = UIKit.Label(t, "", 24, UIKit.Gold, new Vector2(1, 1), new Vector2(-34, -44), new Vector2(420, 40), TextAlignmentOptions.TopRight);
            var ids = JunkCatalog.All;
            for (int i = 0; i < ids.Count; i++)
            {
                var def = ItemCatalog.Get(ids[i]);
                int col = i % 6, row = i / 6;
                var back = UIKit.Panel(t, def.name, new Vector2(0, 1), new Vector2(34 + col * 210, -108 - row * 146), new Vector2(200, 138), UIKit.InkLight);
                var c = new Card { def = def, back = back };
                c.stripe = UIKit.Panel(back.transform, "Rarity", new Vector2(0, 1), Vector2.zero, new Vector2(200, 5), JunkCatalog.RarityColors[(int)def.rarity]);
                var pic = UIKit.Rect(back.transform, "Picture", new Vector2(0, 1), new Vector2(8, -12), new Vector2(64, 64));
                c.picture = pic.gameObject.AddComponent<Image>();
                c.picture.preserveAspect = true; c.picture.raycastTarget = false;
                c.name = UIKit.Label(back.transform, "", 15, UIKit.Cream, new Vector2(0, 1), new Vector2(78, -12), new Vector2(116, 40));
                c.tag = UIKit.Label(back.transform, "", 11, JunkCatalog.RarityColors[(int)def.rarity], new Vector2(0, 1), new Vector2(78, -56), new Vector2(116, 16));
                c.blurb = UIKit.Label(back.transform, "", 11, UIKit.Muted, new Vector2(0, 1), new Vector2(8, -80), new Vector2(186, 54));
                cards.Add(c);
            }
            footer = UIKit.Label(t, "", 15, UIKit.Muted, new Vector2(0, 0), new Vector2(34, 30), new Vector2(760, 44));
            UIKit.MakeButton(t, "CLOSE  (J / ESC)", new Vector2(1, 0), new Vector2(-34, 26), new Vector2(220, 46), Close, out _);
            window.SetActive(false);
        }

        void BuildPopup(RectTransform root)
        {
            var panel = UIKit.Panel(root, "New find", new Vector2(1, .5f), new Vector2(-24, 80), new Vector2(430, 158), UIKit.Ink);
            popup = panel.rectTransform;
            popup.pivot = new Vector2(1, .5f);
            var t = panel.transform;
            popupStripe = UIKit.Panel(t, "Rarity", new Vector2(0, .5f), Vector2.zero, new Vector2(6, 158), UIKit.Gold);
            popupStripe.rectTransform.pivot = new Vector2(0, .5f);
            var pic = UIKit.Rect(t, "Picture", new Vector2(0, .5f), new Vector2(18, 6), new Vector2(104, 104));
            pic.pivot = new Vector2(0, .5f);
            popupPicture = pic.gameObject.AddComponent<Image>();
            popupPicture.preserveAspect = true; popupPicture.raycastTarget = false;
            popupHead = UIKit.Label(t, "", 14, UIKit.Gold, new Vector2(0, 1), new Vector2(134, -12), new Vector2(284, 20));
            popupName = UIKit.Label(t, "", 21, UIKit.Cream, new Vector2(0, 1), new Vector2(134, -32), new Vector2(284, 28));
            popupBlurb = UIKit.Label(t, "", 13, UIKit.Muted, new Vector2(0, 1), new Vector2(134, -62), new Vector2(284, 60));
            popupCount = UIKit.Label(t, "", 12, UIKit.Gold, new Vector2(0, 0), new Vector2(134, 8), new Vector2(284, 18));
            popup.gameObject.SetActive(false);
        }

        void OnFound(ItemDef def, bool first)
        {
            pending.Enqueue((def, first));
            if (first)
            {
                ProceduralSfx.Play(def.rarity >= Rarity.Rare ? ProceduralSfx.Fanfare : ProceduralSfx.Objective, .55f);
                // Mossback is visibly relieved to be rid of the really silly stuff.
                if (def.rarity >= Rarity.Uncommon)
                {
                    var giant = FindFirstObjectByType<MossbackSkeleton>();
                    if (giant) giant.Delight();
                }
            }
        }

        void ShowNext()
        {
            var (def, first) = pending.Dequeue();
            var e = GuildEconomy.Instance;
            var rc = JunkCatalog.RarityColors[(int)def.rarity];
            popupStripe.color = rc;
            popupHead.text = (first ? "NEW FIND!  " : "FOUND AGAIN  ") + $"<color=#{JunkCatalog.RarityHex(def.rarity)}>{JunkCatalog.RarityName(def.rarity)}</color>";
            popupHead.color = first ? UIKit.Gold : UIKit.Muted;
            popupName.text = def.name;
            popupBlurb.text = def.blurb;
            popupPicture.sprite = ItemIcons.Get(def);
            popupPicture.enabled = popupPicture.sprite;
            int n = e ? e.Found.Count : 0;
            popupCount.text = $"{n} / {JunkCatalog.All.Count} in your collector's book  ·  sells for {def.sellValue}";
            popup.gameObject.SetActive(true);
            popupTime = 0;
        }

        public void Open()
        {
            if (!window) return;
            if (GuildShopUI.Instance && GuildShopUI.Instance.IsOpen) GuildShopUI.Instance.Close();
            window.SetActive(true); openedAt = Time.unscaledTime;
            Refresh(); GameUI.RefreshCursor();
        }

        public void Close()
        {
            if (!window) return;
            window.SetActive(false); GameUI.MarkClosed(); GameUI.RefreshCursor();
        }

        void Update()
        {
            // New find card: slide in, hold, slide out.
            if (popupTime < 0 && pending.Count > 0 && popup) ShowNext();
            if (popupTime >= 0)
            {
                popupTime += Time.unscaledDeltaTime;
                float slideIn = Mathf.SmoothStep(0, 1, Mathf.Clamp01(popupTime / .25f));
                float slideOut = Mathf.SmoothStep(0, 1, Mathf.Clamp01((popupTime - PopupSeconds + .3f) / .3f));
                popup.anchoredPosition = new Vector2(-24 + (1 - slideIn) * 460 + slideOut * 460, 80);
                popup.localScale = Vector3.one * (1 + .06f * Mathf.Sin(Mathf.Clamp01(popupTime / .35f) * Mathf.PI));
                if (popupTime > PopupSeconds) { popupTime = -1; popup.gameObject.SetActive(false); }
            }

            var g = Expedition.Instance;
            bool playing = g && g.IsPlaying && !g.Paused;
            if (GameInput.Collection.WasPressedThisFrame() && (playing || IsOpen) && Time.unscaledTime - openedAt > .15f)
            {
                if (IsOpen) Close(); else if (!GameUI.CapturesInput) Open();
            }
            if (IsOpen && GameInput.Brace.WasPressedThisFrame() && Time.unscaledTime - openedAt > .2f) Close();
        }

        void Refresh()
        {
            var e = GuildEconomy.Instance;
            int have = 0;
            foreach (var c in cards)
            {
                bool found = e && e.Found.Contains(c.def.id);
                if (found) have++;
                c.name.text = found ? c.def.name : "???";
                c.tag.text = JunkCatalog.RarityName(c.def.rarity);
                c.blurb.text = found ? c.def.blurb : "Still lost somewhere in the coat.";
                c.picture.sprite = ItemIcons.Get(c.def);
                c.picture.enabled = c.picture.sprite;
                c.picture.color = found ? Color.white : new Color(0, 0, 0, .55f);
                c.back.color = found ? new Color(.1f, .2f, .17f, .96f) : UIKit.InkLight;
            }
            count.text = $"{have} / {cards.Count} found";
            footer.text = have == cards.Count
                ? "<color=#86D8A0>Every last thing. Mossback has never been so tidy.</color>"
                : "Scrub grime, pick burrs and pull things that stick out of the fur. Rare finds are worth a fortune at the yard.";
        }
    }
}
