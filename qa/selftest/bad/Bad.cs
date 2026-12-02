// Harness self-test: must FAIL. Contains deliberate errors the harness has to catch.
using UnityEngine;
using UnityEngine.UI;

namespace FarmTycoon.QaSample
{
    public class Bad : MonoBehaviour
    {
        void Start()
        {
            var t = gameObject.AddComponent<Text>();
            t.colour = Color.red;                 // CS1061: no such member (real uGUI API check)
            Sprite.Create(null);                  // CS1501: wrong overload
            GetComponent<Rigidbody2D>().velocity = Vector2.zero; // CS0618 obsolete in Unity 6 (linearVelocity)
            float x = Input.mousePosition.x;      // legacy Input unguarded -> CS0103 in input-system-only configs
#if !ENABLE_INPUT_SYSTEM
            var m = UnityEngine.InputSystem.Mouse.current;  // InputSystem unguarded -> error in [legacy]
#endif
#if ENABLE_INPUT_SYSTEM
            int dup = 1;                          // both branches compiled in "Both" mode ->
#endif
#if ENABLE_LEGACY_INPUT_MANAGER
            int dup = 2;                          // CS0128 only in [bothinput]
#endif
        }
    }
}
