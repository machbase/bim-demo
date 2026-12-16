import * as T from "./three.module.min.js";
export function building(div, layout, spaces, select) {
  const renderer = new T.WebGLRenderer({ alpha: true, antialias: true });
  const camera = new T.OrthographicCamera(-1, 1, 1, -1, 0.1, 500);
  const scene = new T.Scene(),
    ray = new T.Raycaster(),
    tip = div.querySelector("#tip");
  renderer.setPixelRatio(Math.min(devicePixelRatio, 2));
  const canvas = renderer.domElement;
  div.append(canvas);
  const light = new T.DirectionalLight(0xffffff, 2);
  light.position.set(50, 20, 90);
  scene.add(light, new T.HemisphereLight(0xffffff, 0xbad7ed, 1.7));
  const line = new T.LineBasicMaterial({
    color: 0xffffff,
    transparent: true,
    opacity: 0.91,
  });
  const rooms = layout.map((s) => {
    const path = (points) =>
      points.map(([x, y]) => new T.Vector2(x + 26, y - 25));
    const shape = new T.Shape(path(s.outline));
    shape.holes = s.holes.map((h) => new T.Path(path(h)));
    const geo = new T.ExtrudeGeometry(shape, {
      depth: Math.min(s.height, 3) * 0.54,
      bevelEnabled: false,
    });
    const mesh = new T.Mesh(
      geo,
      new T.MeshLambertMaterial({ side: T.DoubleSide }),
    );
    mesh.add(new T.LineSegments(new T.EdgesGeometry(geo), line));
    mesh.userData = spaces.find((n) => n.id === s.id);
    scene.add(mesh);
    return mesh;
  });
  let yaw = 0.63,
    pitch = 0.84,
    zoom = 1,
    drag,
    visible = [],
    hover;
  const draw = () => {
    if (!div.clientWidth || !div.clientHeight) return;
    const aspect = div.clientWidth / div.clientHeight,
      s = Math.max(35, 43 / aspect) / zoom;
    camera.left = -aspect * s;
    camera.right = aspect * s;
    camera.top = s;
    camera.bottom = -s;
    camera.up.set(0, 0, 1);
    camera.position.set(
      120 * Math.sin(yaw) * Math.cos(pitch),
      -120 * Math.cos(yaw) * Math.cos(pitch),
      120 * Math.sin(pitch),
    );
    camera.lookAt(0, 0, 0);
    camera.updateProjectionMatrix();
    renderer.render(scene, camera);
  };
  new ResizeObserver(() => {
    renderer.setSize(div.clientWidth, div.clientHeight);
    draw();
  }).observe(div);
  function show(floor, id, affected = []) {
    tip.hidden = true;
    hover = null;
    for (const m of rooms) {
      const n = m.userData;
      m.visible = n.floor === floor;
      const chosen = n.id === id,
        alarm = ["1A03", "2C22", "2D20"].includes(n.code);
      m.position.z = chosen ? 2 : alarm ? 0.5 : 0;
      m.material.color.set(
        chosen
          ? 0x009681
          : alarm
            ? 0xf4825d
            : affected.includes(n.id)
              ? 0x69a0d3
              : n.area > 60
                ? 0xa9c8d3
                : 0xc1d8df,
      );
      m.material.emissive.set(0);
    }
    visible = rooms.filter((m) => m.visible);
    draw();
  }
  function hit(e) {
    const r = canvas.getBoundingClientRect();
    ray.setFromCamera(
      {
        x: (2 * (e.clientX - r.left)) / r.width - 1,
        y: 1 - (2 * (e.clientY - r.top)) / r.height,
      },
      camera,
    );
    return ray.intersectObjects(visible, false)[0]?.object;
  }
  canvas.onpointerdown = (e) => {
    drag = [e.clientX, e.clientY, yaw, pitch];
    canvas.setPointerCapture(e.pointerId);
  };
  canvas.onpointermove = (e) => {
    if (drag) {
      yaw = drag[2] - (e.clientX - drag[0]) * 0.008;
      pitch = Math.min(
        1.56,
        Math.max(0.23, drag[3] + (e.clientY - drag[1]) * 0.009),
      );
      tip.hidden = true;
      draw();
      return;
    }
    const m = hit(e);
    if (m !== hover) {
      hover?.material.emissive.set(0);
      hover = m;
      m?.material.emissive.set(0x35554f);
      draw();
    }
    tip.hidden = !m;
    if (m) {
      tip.textContent = m.userData.code + " · " + m.userData.label;
      tip.style.left =
        Math.max(
          0,
          Math.min(e.offsetX + 10, div.clientWidth - tip.offsetWidth - 5),
        ) + "px";
      tip.style.top = Math.max(0, e.offsetY - 35) + "px";
    }
  };
  canvas.onpointerleave = () => {
    tip.hidden = true;
  };
  canvas.onpointerup = (e) => {
    if (drag && Math.hypot(e.clientX - drag[0], e.clientY - drag[1]) < 4) {
      const m = hit(e);
      if (m) select(m.userData);
    }
    drag = null;
  };
  const scale = (f) => {
    zoom = Math.max(0.65, Math.min(4, zoom * f));
    draw();
  };
  div.querySelector("#plus").onclick = () => scale(1.22);
  div.querySelector("#minus").onclick = () => scale(0.82);
  div.querySelector("#reset").onclick = () => {
    zoom = 1;
    yaw = 0.63;
    pitch = 0.84;
    draw();
  };
  return show;
}
