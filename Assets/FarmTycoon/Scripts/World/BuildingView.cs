using UnityEngine;

namespace FarmTycoon
{
    /// <summary>
    /// Visual for one building: body sprite, crop overlay (fields), world-space progress bar, bobbing bubble with
    /// the ready item, and squash "pop" / build animations. Reads state every frame; owns no game logic.
    /// </summary>
    public class BuildingView : MonoBehaviour
    {
        public BuildingState State { get; private set; }
        public BuildingDef Def { get; private set; }

        Transform body;                 // scaled by pop animation
        SpriteRenderer bodySr, cropSr;
        Transform barRoot, bubbleRoot;
        SpriteRenderer barBg, barFill, bubbleSr, bubbleIcon;
        string cropSpriteName, bubbleIconName, bodySpriteName;
        float spriteHeight, spriteWidth;
        float sortY; // world y of the footprint center (sort point)
        float popT = -1f, buildT = -1f, bubbleT;
        bool bubbleVisible;
        float phase;

        const float PopDuration = 0.32f;
        const float BuildDuration = 0.45f;
        const float BarWidth = 1.4f;

        public void Init(BuildingState s, bool playBuildAnim)
        {
            State = s;
            Def = Database.GetBuilding(s.defId);
            phase = Random.value * 10f;

            body = new GameObject("Body").transform;
            body.SetParent(transform, false);
            bodySr = SpriteLibrary.AddRenderer(body.gameObject, null, 0);
            UpdateBodySprite();

            if (Def.kind == BuildingKind.Field)
            {
                var c = new GameObject("Crop");
                c.transform.SetParent(body, false);
                cropSr = SpriteLibrary.AddRenderer(c, null, 0);
                cropSr.enabled = false;
            }

            // Progress bar (White sprite has a left-center pivot, so scale.x == width).
            barRoot = new GameObject("Bar").transform;
            barRoot.SetParent(transform, false);
            barBg = SpriteLibrary.AddRenderer(new GameObject("BarBg"), SpriteLibrary.White, 0);
            barBg.transform.SetParent(barRoot, false);
            barBg.transform.localPosition = new Vector3(-BarWidth * 0.5f - 0.04f, 0f, 0f);
            barBg.transform.localScale = new Vector3(BarWidth + 0.08f, 0.2f, 1f);
            barBg.color = new Color(0.16f, 0.1f, 0.05f, 0.75f);
            barFill = SpriteLibrary.AddRenderer(new GameObject("BarFill"), SpriteLibrary.White, 0);
            barFill.transform.SetParent(barRoot, false);
            barFill.transform.localPosition = new Vector3(-BarWidth * 0.5f, 0f, 0f);
            barFill.transform.localScale = new Vector3(0f, 0.12f, 1f);
            barRoot.gameObject.SetActive(false);

            // Bubble with icon.
            bubbleRoot = new GameObject("Bubble").transform;
            bubbleRoot.SetParent(transform, false);
            bubbleSr = SpriteLibrary.AddRenderer(bubbleRoot.gameObject, SpriteLibrary.Get("ui_bubble"), 0);
            var ic = new GameObject("Icon");
            ic.transform.SetParent(bubbleRoot, false);
            ic.transform.localPosition = new Vector3(0f, 0.07f, 0f);
            ic.transform.localScale = new Vector3(0.62f, 0.62f, 1f);
            bubbleIcon = SpriteLibrary.AddRenderer(ic, null, 0);
            bubbleRoot.gameObject.SetActive(false);

            Refresh();
            if (playBuildAnim)
            {
                buildT = 0f;
                body.localScale = new Vector3(1.25f, 0.4f, 1f);
            }
        }

        /// <summary>Re-applies position/sorting from state (called on OnBuildingsChanged).</summary>
        public void Refresh()
        {
            if (State == null || Def == null) return;
            UpdateBodySprite(); // v2: dock repaired at level 5, path variant follows the position after a move
            transform.position = Iso.FootprintBase(State.x, State.y);
            sortY = Iso.FootprintCenter(State.x, State.y, Def.width, Def.height).y;
            bool flat = IsFlat;
            int order = flat ? WorldGrid.FlatSortOrder(sortY) : Iso.SortOrder(sortY);
            bodySr.sortingOrder = order;
            if (cropSr != null) cropSr.sortingOrder = order + 1;

            int top = Iso.SortOrder(sortY) + 3000;
            barBg.sortingOrder = top;
            barFill.sortingOrder = top + 1;
            bubbleSr.sortingOrder = top + 5;
            bubbleIcon.sortingOrder = top + 6;

            // Above the sprite top, but never absurdly high for tall art.
            float barY = Mathf.Min(spriteHeight, Def.width * 1.0f + 2.2f) + 0.12f;
            barRoot.localPosition = new Vector3(0f, barY, 0f);
        }

        bool IsFlat { get { return Def.kind == BuildingKind.Field || Def.flat; } }

        void UpdateBodySprite()
        {
            var gm = GameManager.I;
            string n = Database.SpriteFor(Def, State.x, State.y, gm != null ? gm.Level : 1);
            if (n == bodySpriteName) return;
            bodySpriteName = n;
            bodySr.sprite = SpriteLibrary.Get(n);
            spriteHeight = bodySr.sprite != null ? bodySr.sprite.bounds.max.y : Def.height;
            spriteWidth = bodySr.sprite != null ? bodySr.sprite.bounds.size.x : Def.width * 2f;
        }

        public void Pop()
        {
            popT = 0f;
        }

        float BarY { get { return barRoot.localPosition.y; } }

        void Update()
        {
            var gm = GameManager.I;
            if (gm == null || State == null) return;

            bool showBar = false;
            float progress = 0f;
            string bubbleItem = null;

            if (Def.kind == BuildingKind.Field)
            {
                bool hasCrop = !string.IsNullOrEmpty(State.cropId);
                var crop = hasCrop ? Database.GetCrop(State.cropId) : null;
                if (crop != null)
                {
                    bool ready = gm.IsFieldReady(State);
                    progress = gm.GetProgress(State);
                    int stage = ready ? 3 : progress < 0.33f ? 1 : 2;
                    string sn = crop.StageSprite(stage);
                    if (sn != cropSpriteName)
                    {
                        cropSpriteName = sn;
                        cropSr.sprite = SpriteLibrary.Get(sn);
                    }
                    cropSr.enabled = true;
                    showBar = !ready;
                    if (ready) bubbleItem = Database.GetItem(crop.itemId).icon;
                }
                else if (cropSr.enabled)
                {
                    cropSr.enabled = false;
                    cropSpriteName = null;
                }
            }
            else if (Def.kind == BuildingKind.Dock)
            {
                // v2: ship in port with unfilled crates -> bubble invites a tap.
                var sh = gm.Ship;
                if (sh != null && sh.docked && !ShipSystem.AllFilled(sh)) bubbleItem = "icon_ship";
            }
            else if (Def.kind == BuildingKind.Producer)
            {
                if (State.producing)
                {
                    showBar = true;
                    progress = gm.GetProgress(State);
                }
                if (State.storedOutput > 0 && Def.recipe != null)
                    bubbleItem = Database.GetItem(Def.recipe.output.itemId).icon;
            }

            // Progress bar.
            if (barRoot.gameObject.activeSelf != showBar) barRoot.gameObject.SetActive(showBar);
            if (showBar)
            {
                barFill.transform.localScale = new Vector3(BarWidth * Mathf.Clamp01(progress), 0.12f, 1f);
                barFill.color = Color.Lerp(new Color(0.98f, 0.78f, 0.25f), new Color(0.45f, 0.86f, 0.3f), progress);
            }

            // Bubble.
            bool wantBubble = bubbleItem != null;
            if (wantBubble != bubbleVisible)
            {
                bubbleVisible = wantBubble;
                bubbleRoot.gameObject.SetActive(wantBubble);
                bubbleT = 0f;
            }
            if (wantBubble)
            {
                if (bubbleItem != bubbleIconName)
                {
                    bubbleIconName = bubbleItem;
                    bubbleIcon.sprite = SpriteLibrary.Get(bubbleItem);
                }
                bubbleT += Time.deltaTime;
                float appear = Mathf.Clamp01(bubbleT / 0.25f);
                float s = appear < 1f ? EaseOutBack(appear) : 1f;
                float bob = Mathf.Sin((Time.time + phase) * 3f) * 0.08f;
                bubbleRoot.localPosition = new Vector3(0f, BarY + 0.42f + bob, 0f);
                bubbleRoot.localScale = new Vector3(s, s, 1f);
            }

            // Body animations: build drop-in > tap pop > gentle "working" pulse.
            Vector3 scale = Vector3.one;
            if (buildT >= 0f)
            {
                buildT += Time.deltaTime;
                float k = Mathf.Clamp01(buildT / BuildDuration);
                float sy = Mathf.LerpUnclamped(0.4f, 1f, EaseOutBack(k));
                float sx = Mathf.Lerp(1.25f, 1f, k);
                scale = new Vector3(sx, sy, 1f);
                if (k >= 1f) buildT = -1f;
            }
            else if (popT >= 0f)
            {
                popT += Time.deltaTime;
                float k = Mathf.Clamp01(popT / PopDuration);
                float s = Mathf.Sin(k * Mathf.PI * 3f) * 0.11f * (1f - k);
                scale = new Vector3(1f + s, 1f - s, 1f);
                if (k >= 1f) popT = -1f;
            }
            else if (Def.kind == BuildingKind.Producer && State.producing)
            {
                float s = Mathf.Sin((Time.time + phase) * 5f) * 0.012f;
                scale = new Vector3(1f - s, 1f + s, 1f);
            }
            body.localScale = scale;
        }

        static float EaseOutBack(float t)
        {
            const float c1 = 1.70158f, c3 = c1 + 1f;
            float u = t - 1f;
            return 1f + c3 * u * u * u + c1 * u * u;
        }

        /// <summary>World y of the sort point (footprint center); lower = in front.</summary>
        public float SortY { get { return sortY; } }

        /// <summary>Hit area: footprint diamond (grid space), the inset sprite rect (world), and the bubble when visible.</summary>
        public bool HitTest(Vector2 world, out bool onBubble, out bool onFootprint)
        {
            onBubble = false;
            onFootprint = false;
            if (State == null || Def == null) return false;
            if (bubbleVisible)
            {
                Vector3 bp = bubbleRoot.position;
                if (Mathf.Abs(world.x - bp.x) < 0.45f && Mathf.Abs(world.y - bp.y) < 0.5f) { onBubble = true; return true; }
            }
            Vector2 g = Iso.WorldToGrid(world);
            if (g.x >= State.x && g.x < State.x + Def.width && g.y >= State.y && g.y < State.y + Def.height)
            {
                onFootprint = true;
                return true;
            }
            if (IsFlat) return false; // flat (fields, paths): footprint only
            Vector3 b = transform.position;
            float half = spriteWidth * 0.5f * 0.8f;
            // Above the footprint's side vertices only (the lower diamond half is covered by the footprint test).
            float bottom = b.y + Def.height * Iso.HalfH;
            return world.x >= b.x - half && world.x <= b.x + half && world.y >= bottom && world.y <= b.y + spriteHeight * 0.92f;
        }
    }
}
