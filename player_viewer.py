"""Three.js GLB viewer for the player's 3D body profile (used by football_app_final.py).

Models come from tools/build_footballer_glb.py (CC0 Quaternius pack):
assets/models/footballer.glb + footballer_hair.glb. Without them render_player_glb()
returns False and the app keeps its original Plotly figure.
"""
import base64
import json
import os

import streamlit.components.v1 as components

HERE = os.path.dirname(os.path.abspath(__file__))
MODEL_PATH = os.path.join(HERE, "assets", "models", "footballer.glb")
HAIR_PATH = os.path.join(HERE, "assets", "models", "footballer_hair.glb")
THREE = "https://cdn.jsdelivr.net/npm/three@0.160.0"

_model_cache = {}


def glb_available():
    return os.path.isfile(MODEL_PATH) and os.path.isfile(HAIR_PATH)


def _model_b64(path):
    mtime = os.path.getmtime(path)
    cached = _model_cache.get(path)
    if not cached or cached[0] != mtime:
        with open(path, "rb") as f:
            cached = _model_cache[path] = (mtime, base64.b64encode(f.read()).decode("ascii"))
    return cached[1]


_HTML = r"""
<div id="wrap" style="position:relative;width:100%;height:__H__px;border-radius:18px;overflow:hidden;
  background:radial-gradient(circle at 50% 28%,#f7fafb,#d6e2e9)">
  <div id="msg" style="position:absolute;top:10px;width:100%;text-align:center;font:600 14px Arial;color:#233746;pointer-events:none">
    Interactive 3D Body Profile · __BT__ · __H_CM__ cm</div>
  <div style="position:absolute;bottom:8px;width:100%;text-align:center;font:12px Arial;color:#6d7d90;pointer-events:none">
    drag to rotate · scroll to zoom</div>
</div>
<script type="importmap">{"imports":{"three":"__THREE__/build/three.module.js","three/addons/":"__THREE__/examples/jsm/"}}</script>
<script type="module">
import * as THREE from "three";
import { GLTFLoader } from "three/addons/loaders/GLTFLoader.js";
import { OrbitControls } from "three/addons/controls/OrbitControls.js";
import { RoomEnvironment } from "three/addons/environments/RoomEnvironment.js";
const P = __PARAMS__;
const msg = document.getElementById("msg");
const wrap = document.getElementById("wrap");
try {
const renderer = new THREE.WebGLRenderer({antialias:true, alpha:true});
renderer.setPixelRatio(Math.min(devicePixelRatio, 2));
renderer.setSize(wrap.clientWidth, wrap.clientHeight);
renderer.shadowMap.enabled = true;
renderer.shadowMap.type = THREE.PCFSoftShadowMap;
renderer.toneMapping = THREE.ACESFilmicToneMapping;
renderer.toneMappingExposure = 1.05;
renderer.outputColorSpace = THREE.SRGBColorSpace;
wrap.appendChild(renderer.domElement);

const scene = new THREE.Scene();
const pmrem = new THREE.PMREMGenerator(renderer);
scene.environment = pmrem.fromScene(new RoomEnvironment(), 0.04).texture;
scene.environmentIntensity = 0.4;
const camera = new THREE.PerspectiveCamera(28, wrap.clientWidth / wrap.clientHeight, 0.1, 50);
const controls = new OrbitControls(camera, renderer.domElement);
controls.enableDamping = true; controls.dampingFactor = 0.08;
controls.minDistance = 1.6; controls.maxDistance = 8;
controls.maxPolarAngle = Math.PI * 0.53;
controls.enablePan = false;
controls.autoRotate = true; controls.autoRotateSpeed = 1.2;
controls.addEventListener("start", () => { controls.autoRotate = false; });

const key = new THREE.DirectionalLight(0xfff4e6, 2.4);
key.position.set(2.5, 4.5, 3.5); key.castShadow = true;
key.shadow.mapSize.set(2048, 2048);
Object.assign(key.shadow.camera, {left:-1.6, right:1.6, top:2.4, bottom:-0.6, near:1, far:14});
key.shadow.bias = -0.0003; key.shadow.normalBias = 0.02;
scene.add(key);
const rim = new THREE.DirectionalLight(0xa9d1ff, 1.3);
rim.position.set(-3.5, 2.5, -3); scene.add(rim);
scene.add(new THREE.HemisphereLight(0xffffff, 0xa4b6c0, 0.35));

const bc = document.createElement("canvas"); bc.width = bc.height = 128;
const bx = bc.getContext("2d"), gr = bx.createRadialGradient(64, 64, 0, 64, 64, 64);
gr.addColorStop(0, "rgba(30,45,60,.55)"); gr.addColorStop(.5, "rgba(30,45,60,.26)"); gr.addColorStop(1, "rgba(30,45,60,0)");
bx.fillStyle = gr; bx.fillRect(0, 0, 128, 128);
const blob = new THREE.Mesh(new THREE.PlaneGeometry(0.95, 0.6), new THREE.MeshBasicMaterial({map: new THREE.CanvasTexture(bc), transparent: true, depthWrite: false}));
blob.rotation.x = -Math.PI / 2; blob.position.y = 0.004; scene.add(blob);
const disc = new THREE.Mesh(new THREE.CircleGeometry(0.7, 64), new THREE.MeshBasicMaterial({color: 0xffffff, transparent: true, opacity: 0.35}));
disc.rotation.x = -Math.PI / 2; disc.position.y = 0.001; scene.add(disc);
const ring = new THREE.Mesh(new THREE.RingGeometry(0.69, 0.71, 96), new THREE.MeshBasicMaterial({color: 0x8fa2ad}));
ring.rotation.x = -Math.PI / 2; ring.position.y = 0.002; scene.add(ring);

const b64buf = s => Uint8Array.from(atob(s), c => c.charCodeAt(0)).buffer;
const parse = (s) => new Promise((ok, bad) => new GLTFLoader().parse(b64buf(s), "", ok, bad));
const fatU = {value: 0};

// Per-vertex attributes (kmask: garment coverage, kacc: trim colour, kfat: body-mass inflate weight) are
// consumed here; the same patch is used for skin and garments so inflation keeps the kit above the body.
const SLIM = 0.019 * (P.type.slim || 1);
function patch(mat, accent, slim = 0) {
  mat.onBeforeCompile = sh => {
    sh.uniforms.uFat = fatU; sh.uniforms.uSlim = {value: slim * SLIM};
    sh.uniforms.uAccent = {value: new THREE.Color(accent || 0xffffff)};
    sh.vertexShader = sh.vertexShader
      .replace("#include <common>", "#include <common>\nattribute float kfat;attribute float kslim;attribute float kmask;attribute float kacc;varying float vK;varying float vA;uniform float uFat;uniform float uSlim;")
      .replace("#include <begin_vertex>", "#include <begin_vertex>\ntransformed += objectNormal * (uFat * kfat - uSlim * kslim); vK = kmask; vA = kacc;");
    sh.fragmentShader = sh.fragmentShader
      .replace("#include <common>", "#include <common>\nvarying float vK;varying float vA;uniform vec3 uAccent;")
      .replace("#include <clipping_planes_fragment>", "#include <clipping_planes_fragment>\nif (vK < 0.5) discard;")
      .replace("#include <color_fragment>", "#include <color_fragment>\ndiffuseColor.rgb = mix(diffuseColor.rgb, uAccent, step(0.5, vA));");
  };
  mat.customProgramCacheKey = () => "kit" + (accent || "") + "|" + slim;
  return mat;
}

const cl = (x, a = 0, b = 1) => Math.max(a, Math.min(b, x));
function rotateWorld(bone, axis, ang) {
  bone.updateWorldMatrix(true, false);
  const pq = bone.parent.getWorldQuaternion(new THREE.Quaternion());
  const bq = bone.getWorldQuaternion(new THREE.Quaternion());
  const wq = new THREE.Quaternion().setFromAxisAngle(axis, ang);
  bone.quaternion.copy(pq.invert().multiply(wq).multiply(bq));
  bone.updateMatrixWorld(true);
}

async function build() {
  const [bodyGltf, hairGltf] = await Promise.all([parse(P.glb), parse(P.hair)]);
  const root = bodyGltf.scene;
  scene.add(root);
  root.updateMatrixWorld(true);
  let body = null;
  root.traverse(o => { if (o.isSkinnedMesh && /superhero/i.test(o.name)) body = o; });
  if (!body) throw new Error("body mesh not found");
  const sk = body.skeleton, bones = {};
  sk.bones.forEach(b => bones[b.name] = b);
  const wp = n => bones[n].getWorldPosition(new THREE.Vector3());

  // ---- per-vertex region weights from the bind pose ----
  const geo = body.geometry, pos = geo.attributes.position, nrm = geo.attributes.normal;
  const si = geo.attributes.skinIndex, sw = geo.attributes.skinWeight, n = pos.count;
  const seg = {};
  for (const s of ["l", "r"]) {
    for (const [k, a, b] of [["arm", "upperarm_", "lowerarm_"], ["thigh", "thigh_", "calf_"], ["calf", "calf_", "foot_"]]) {
      const A = wp(a + s), B = wp(b + s);
      seg[k + s] = {A, d: B.clone().sub(A), len2: B.distanceToSquared(A)};
    }
  }
  const tOf = (k, v) => { const g = seg[k]; return v.clone().sub(g.A).dot(g.d) / g.len2; };
  const fatW = {pelvis:1, spine_01:1, spine_02:1, spine_03:.9, clavicle:.5, upperarm:.5, lowerarm:.25, thigh:.85, calf:.5, neck_01:.15};
  const mJ = new Float32Array(n), aJ = new Float32Array(n), mS = new Float32Array(n), mK = new Float32Array(n),
        aK = new Float32Array(n), sL = new Float32Array(n), oJ = new Float32Array(n), mB = new Float32Array(n), aB = new Float32Array(n), fat = new Float32Array(n);
  const v = new THREE.Vector3();
  const nS = new Float32Array(nrm.array), oS = new Float32Array(n), nJ = new Float32Array(nrm.array), invM = body.matrixWorld.clone().invert(), zc = wp("spine_02").z;
  const rad = new THREE.Vector3(), nn = new THREE.Vector3();
  for (let i = 0; i < n; i++) {
    v.fromBufferAttribute(pos, i).applyMatrix4(body.matrixWorld);
    const w = {};
    for (let k = 0; k < 4; k++) {
      const wt = sw.getComponent(i, k); if (!wt) continue;
      const nm = sk.bones[si.getComponent(i, k)].name;
      w[nm] = (w[nm] || 0) + wt;
    }
    const g = nm => w[nm] || 0;
    let jersey = g("spine_01") + g("spine_02") + g("spine_03") + g("clavicle_l") + g("clavicle_r");
    let trim = 0, shorts = g("pelvis") + 0.6 * g("spine_01"), sock = 0, boot = 0, f = 0;
    for (const nm in w) f += w[nm] * (fatW[nm.replace(/_[lr]$/, "")] || 0);
    for (const s of ["l", "r"]) {
      const wa = g("upperarm_" + s);
      if (wa) {
        const t = tOf("arm" + s, v);
        jersey += wa * cl((0.56 - t) / 0.07);
        trim = Math.max(trim, wa * cl((0.075 - Math.abs(t - 0.5)) / 0.02));
      }
      const wt = g("thigh_" + s);
      if (wt) shorts += wt * cl((0.80 - tOf("thigh" + s, v)) / 0.08);
      const wc = g("calf_" + s);
      if (wc) {
        const t = tOf("calf" + s, v);
        sock += wc * cl((t - 0.05) / 0.05);
        boot += 0.6 * wc * cl((t - 0.86) / 0.05);
        aK[i] = Math.max(aK[i], wc * cl((0.24 - t) / 0.04));
      }
      sock += 0.6 * (g("foot_" + s) + g("ball_" + s));
      boot += g("foot_" + s) + g("ball_" + s);
    }
    trim = Math.max(trim, cl((g("neck_01") - 0.1) / 0.1));                       // collar trim
    let slimW = 0.9 * g("spine_03") + 0.45 * g("spine_02") + 1.0 * (g("clavicle_l") + g("clavicle_r"));
    for (const s of ["l", "r"]) slimW += 1.15 * g("upperarm_" + s) + 0.3 * g("lowerarm_" + s) + 0.35 * g("thigh_" + s);
    sL[i] = slimW;
    oJ[i] = 0.016 + 0.034 * g("spine_01") + 0.012 * g("spine_02") + 0.006 * (g("upperarm_l") + g("upperarm_r"));
    const tm = 0.8 * cl(g("spine_01") + g("spine_02") + g("spine_03") + 0.6 * (g("clavicle_l") + g("clavicle_r")));
    if (tm > 0) {
      rad.set(v.x, 0, v.z - zc).normalize().transformDirection(invM);
      nn.set(nrm.getX(i), nrm.getY(i), nrm.getZ(i)).multiplyScalar(1 - tm).addScaledVector(rad, tm).normalize();
      nJ[i * 3] = nn.x; nJ[i * 3 + 1] = nn.y; nJ[i * 3 + 2] = nn.z;
    }
    oS[i] = 0.012 + 0.010 * (g("thigh_l") + g("thigh_r"));
    const tp = 0.55 * cl(g("pelvis"));
    if (tp > 0) {
      rad.set(v.x, 0, v.z - zc).normalize().transformDirection(invM);
      nn.set(nrm.getX(i), nrm.getY(i), nrm.getZ(i)).multiplyScalar(1 - tp).addScaledVector(rad, tp).normalize();
      nS[i * 3] = nn.x; nS[i * 3 + 1] = nn.y; nS[i * 3 + 2] = nn.z;
    }
    mJ[i] = jersey; aJ[i] = trim; mS[i] = shorts; mK[i] = sock; mB[i] = boot;
    aB[i] = v.y < 0.012 ? 1 : 0; fat[i] = f;
  }

  // ---- garments: offset copies of the skin that share its skeleton ----
  const rnd = (a) => new THREE.BufferAttribute(a, 1);
  geo.setAttribute("kfat", rnd(fat));
  geo.setAttribute("kmask", rnd(new Float32Array(n).fill(1)));
  geo.setAttribute("kacc", rnd(new Float32Array(n)));
  geo.setAttribute("kslim", rnd(sL));
  patch(body.material, undefined, 1);
  body.castShadow = true; body.receiveShadow = true;
  function garment(mask, acc, offset, mat, normals) {
    const g = new THREE.BufferGeometry();
    const p = new Float32Array(pos.array);
    for (let i = 0; i < n; i++) for (let c = 0; c < 3; c++) p[i * 3 + c] += nrm.array[i * 3 + c] * (typeof offset === "number" ? offset : offset[i]);
    g.setAttribute("position", new THREE.BufferAttribute(p, 3));
    for (const k of ["uv", "skinIndex", "skinWeight"]) g.setAttribute(k, geo.attributes[k]);
    g.setAttribute("normal", normals ? new THREE.BufferAttribute(normals, 3) : geo.attributes.normal);
    g.setAttribute("kmask", rnd(mask)); g.setAttribute("kacc", rnd(acc)); g.setAttribute("kfat", rnd(fat)); g.setAttribute("kslim", rnd(sL));
    g.setIndex(geo.index);
    const m = new THREE.SkinnedMesh(g, mat);
    m.bind(sk, body.bindMatrix);
    m.receiveShadow = true;
    body.parent.add(m);
    return m;
  }
  const K = P.kit;
  const cloth = (c, r = 0.78) => new THREE.MeshPhysicalMaterial({color: c, roughness: r, metalness: 0,
    sheen: 0.5, sheenRoughness: 0.6, sheenColor: new THREE.Color(c).lerp(new THREE.Color(0xffffff), 0.25)});
  const jerseyMesh = garment(mJ, aJ, oJ, patch(cloth(K.jersey), K.trim, 0.45), nJ);
  garment(mS, new Float32Array(n), oS, patch(cloth(K.shorts), K.trim, 0.5), nS);
  garment(mK, aK, 0.006, patch(cloth(K.sock, 0.85), K.trim));
  garment(mB, aB, 0.020, patch(new THREE.MeshPhysicalMaterial({color: K.boot, roughness: 0.35, metalness: 0.1,
    clearcoat: 0.6, clearcoatRoughness: 0.3}), K.bootAccent));

  // ---- hair shares the body skeleton (identical joint order) ----
  const hairs = [];
  hairGltf.scene.traverse(o => { if (o.isSkinnedMesh) hairs.push(o); });
  for (const o of hairs) {
    const c = o.geometry.attributes.position.count;
    o.geometry.setAttribute("kmask", rnd(new Float32Array(c).fill(1)));
    o.geometry.setAttribute("kacc", rnd(new Float32Array(c)));
    o.geometry.setAttribute("kfat", rnd(new Float32Array(c)));
    o.geometry.setAttribute("kslim", rnd(new Float32Array(c)));
    o.material = patch(o.material.clone());
    o.material.alphaTest = 0.5; o.material.roughness = 0.6;
    o.material.color = new THREE.Color(P.hair_color);
    o.castShadow = true;
    o.parent.remove(o);
    o.bind(sk, body.bindMatrix);
    body.parent.add(o);
  }
  root.traverse(o => { if (o.isMesh) o.frustumCulled = false; });

  // ---- shirt number (back), placed on the un-posed torso surface ----
  const rc = new THREE.Raycaster(new THREE.Vector3(0, wp("spine_03").y - 0.05, -2), new THREE.Vector3(0, 0, 1));
  const hit = rc.intersectObject(jerseyMesh, false)[0];

  // ---- relaxed standing pose (the pack is delivered in a T-pose) ----
  const Z = new THREE.Vector3(0, 0, 1), X = new THREE.Vector3(1, 0, 0);
  for (const s of ["l", "r"]) {
    const dir = Math.sign(wp("upperarm_" + s).x - wp("clavicle_" + s).x) || 1;
    rotateWorld(bones["upperarm_" + s], Z, -dir * 1.36);
    rotateWorld(bones["lowerarm_" + s], X, -0.34);
  }

  // ---- body proportions from the database profile ----
  const hM = P.height_cm / 100;
  const bmi = P.weight_kg / (hM * hM);
  const tw = P.type;
  fatU.value = cl((bmi - 23) * 0.012, -0.03, 0.06) + tw.fat;
  const sh = cl(P.shoulder_cm / 45, 0.86, 1.22) * tw.shoulder * 0.84;
  for (const s of ["l", "r"]) {                                // shoulder width: move the clavicle/arm joints
    bones["clavicle_" + s].position.multiplyScalar(1 + (sh - 1) * 0.9);
    bones["upperarm_" + s].position.multiplyScalar(1 + (sh - 1) * 0.9);
  }
  const legK = 1 + (cl(P.leg_cm / P.height_cm, 0.44, 0.58) / 0.50 - 1) * 0.9 * tw.leg;
  for (const s of ["l", "r"]) {                                // leg length: lengthen thigh and shin joints
    bones["calf_" + s].position.multiplyScalar(legK);
    bones["foot_" + s].position.multiplyScalar(legK);
  }
  root.updateMatrixWorld(true);
  let box = new THREE.Box3().setFromObject(root, true);
  root.scale.setScalar(hM / (box.max.y - box.min.y));          // overall stature
  root.updateMatrixWorld(true);
  box = new THREE.Box3().setFromObject(root, true);
  root.position.y -= box.min.y;
  root.updateMatrixWorld(true);

  if (hit && P.number !== "") {
    const c = document.createElement("canvas"); c.width = 256; c.height = 320;
    const x = c.getContext("2d");
    x.fillStyle = "#ffffff"; x.font = "bold 230px Arial"; x.textAlign = "center"; x.textBaseline = "middle";
    x.fillText(String(P.number), 128, 170);
    const tex = new THREE.CanvasTexture(c); tex.colorSpace = THREE.SRGBColorSpace; tex.anisotropy = 4;
    const plane = new THREE.Mesh(new THREE.PlaneGeometry(0.15, 0.19),
      new THREE.MeshBasicMaterial({map: tex, transparent: true, depthWrite: false}));
    plane.rotation.y = Math.PI;
    plane.position.set(0, hit.point.y, hit.point.z - 0.022 - Math.max(0, fatU.value));
    root.add(plane);
  }

  const H = box.max.y - box.min.y;
  controls.target.set(0, 0.98, 0);
  camera.position.set(2.45, 1.6, 3.9);
  msg.textContent = `Interactive 3D Body Profile · ${P.body_type} · ${P.height_cm.toFixed(0)} cm`;
  window.__ready = true;
}

let visible = true, running = true;
new IntersectionObserver(e => { visible = e[0].isIntersecting; }).observe(wrap);
new ResizeObserver(() => {
  renderer.setSize(wrap.clientWidth, wrap.clientHeight);
  camera.aspect = wrap.clientWidth / wrap.clientHeight; camera.updateProjectionMatrix();
}).observe(wrap);
addEventListener("pagehide", () => { running = false; renderer.dispose(); renderer.forceContextLoss(); });
(function loop() {
  if (!running) return;
  requestAnimationFrame(loop);
  if (!visible) return;
  controls.update();
  renderer.render(scene, camera);
})();
await build();
} catch (e) { console.error(e); msg.textContent = "3D model failed: " + e.message; }
</script>
"""


def build_viewer_html(player, height=640):
    pos = str(player.get("position", "Midfielder"))
    if pos == "Goalkeeper":
        kit = dict(jersey="#1f7a5f", shorts="#16362f", sock="#1f7a5f", trim="#f2f7f4", boot="#1b1d22", bootAccent="#d7ff3f")
    else:
        kit = dict(jersey="#2457a7", shorts="#14264a", sock="#2457a7", trim="#f4f7fb", boot="#1b1d22", bootAccent="#ff7a3d")
    body_type = str(player.get("body_type", "Balanced"))
    types = {  # shoulder: width multiplier, fat: extra bulk (m), leg: leg-length emphasis
        "Lean": dict(shoulder=.95, fat=-.008, leg=1.0, slim=1.15),
        "Balanced": dict(shoulder=1.0, fat=0.0, leg=1.0, slim=1.0),
        "Strong": dict(shoulder=1.05, fat=.010, leg=1.0, slim=.7),
        "Tall": dict(shoulder=.98, fat=-.003, leg=1.1, slim=1.0),
    }
    number = player.get("jersey_number")
    params = dict(
        height_cm=float(player["height_cm"]), weight_kg=float(player["weight_kg"]),
        shoulder_cm=float(player["shoulder_width_cm"]), leg_cm=float(player["leg_length_cm"]),
        type=types.get(body_type, types["Balanced"]), kit=kit, body_type=body_type,
        number=int(number) if number is not None and number == number else "",
        hair_color="#3a2b22",
        glb=_model_b64(MODEL_PATH), hair=_model_b64(HAIR_PATH),
    )
    return (_HTML.replace("__H__", str(height)).replace("__BT__", body_type)
            .replace("__H_CM__", f"{params['height_cm']:.0f}").replace("__THREE__", THREE)
            .replace("__PARAMS__", json.dumps(params)))


def render_player_glb(player, height=640):
    """Render the GLB viewer. Returns False when the models are missing (caller falls back)."""
    if not glb_available():
        return False
    components.html(build_viewer_html(player, height), height=height + 4)
    return True
