/* Draws the banner of the README and the pictures the Microsoft Store asks for: our recipe box with photos of food in it.
   tools/pictures.py runs this inside the app, so it has the app's doodles, lettering and colors.
   o: w, h: size. x, y, s: the middle of the box, its top edge, and how big. cards: [photo, sideways, up, turn]. title: {x, y, size, sub, align}. doodles: [name, x, y, size, turn] */
o => {
  const box = 560, tall = 300, C = o.cards.map(([src, dx, up, turn, w = 250], i) =>
    `<div style="position:absolute;left:${dx - w / 2}px;top:${-up}px;width:${w}px;height:${w * 1.3}px;transform:rotate(${turn}deg);transform-origin:50% 120%;background:#fffdf8;border-radius:12px;padding:12px;box-shadow:0 3px 5px #1d271933,0 14px 30px #1d271940">
      <div style="height:100%;border-radius:5px;background:url(${src}) ${o.at?.[i] || '50% 50%'}/cover"></div></div>`).join('');
  const line = (y, w, c) => `<div style="position:absolute;left:26px;top:${y}px;width:${w}px;height:13px;border-radius:3px;background:${c}"></div>`;
  const D = (o.doodles || []).map(([n, x, y, z, t = 0]) => `<div style="position:absolute;left:${x - z / 2}px;top:${y - z / 2}px;transform:rotate(${t}deg)">${spot(n, z + 'px')}</div>`).join('');
  const T = o.title ? `<div style="position:absolute;${o.title.align === 'left' ? `left:${o.title.x}px;width:${o.w - o.title.x}px` : 'left:0;width:100%;text-align:center'};top:${o.title.y}px;font:400 ${o.title.size}px/1 'Caveat Brush';color:#2d4517">Recipe Box${o.title.sub ? `<div style="font:400 ${o.title.size * .235}px/1.35 Hyper;color:#3d4a37;margin-top:.55em">${o.title.sub}</div>` : ''}</div>` : '';
  document.documentElement.className = ''; document.body.className = '';
  document.body.innerHTML = `<div id="art" style="position:relative;overflow:hidden;width:${o.w}px;height:${o.h}px;background:
      repeating-linear-gradient(0deg,#3e5c2212 0 ${o.check}px,transparent ${o.check}px ${o.check * 2}px),repeating-linear-gradient(90deg,#3e5c2212 0 ${o.check}px,transparent ${o.check}px ${o.check * 2}px),#e3ebdc">
    ${D}<div style="position:absolute;left:${o.x}px;top:${o.y}px;transform:scale(${o.s});transform-origin:0 0">
      <div style="position:absolute;left:${-box / 2 + 26}px;top:-40px;width:${box - 52}px;height:120px;background:#2d4517;border-radius:18px 18px 0 0"></div>${C}
      <div style="position:absolute;left:${-box / 2}px;top:0;width:${box}px;height:${tall}px;background:linear-gradient(#456727,#3a5620);border:13px solid #2d4517;border-radius:42px;box-shadow:0 26px 40px #1d271955">
        <div style="position:absolute;left:50%;top:50%;width:236px;height:118px;margin:-59px -118px;background:#fffdf8;border-radius:16px">${line(33, 184, '#3e5c22')}${line(70, 132, '#a8231c')}</div></div></div>${T}</div>`;
}
