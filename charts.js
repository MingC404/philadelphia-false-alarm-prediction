(() => {
  const popup = document.createElement('div');
  popup.id = 'readout';
  popup.hidden = true;
  popup.setAttribute('role', 'status');
  document.body.append(popup);
  const picker = document.getElementById('tract');
  let active;

  function clear() {
    active?.classList.remove('selected');
    active = null;
    popup.hidden = true;
  }

  function show(mark, x, y) {
    if (active !== mark) {
      clear();
      active = mark;
      if (mark.matches('svg path')) {
        // Raise the selected outline without changing adjacent tracts.
        mark.parentNode.append(mark);
        picker.value = mark.id;
      }
      mark.classList.add('selected');
      popup.replaceChildren(...mark.dataset.tip.split(' | ').map((value, index) => {
        const line = document.createElement(index ? 'div' : 'strong');
        line.textContent = value;
        return line;
      }));
      popup.hidden = false;
    }
    const left = Math.min(x + 14, innerWidth - popup.offsetWidth - 8);
    const top = y > popup.offsetHeight + 24 ? y - popup.offsetHeight - 18 : y + 18;
    popup.style.left = Math.max(8, left) + 'px';
    popup.style.top = Math.min(top, innerHeight - popup.offsetHeight - 6) + 'px';
  }

  function center(mark) {
    const r = mark.getBoundingClientRect();
    show(mark, r.x + r.width/2, r.y + r.height/2);
  }

  document.addEventListener('pointermove', e => {
    if (e.pointerType !== 'mouse') return;
    const mark = e.target.closest('[data-tip]');
    if (mark) show(mark, e.clientX, e.clientY);
    else clear();
  });
  document.addEventListener('click', e => {
    const mark = e.target.closest('[data-tip]');
    if (mark) show(mark, e.clientX, e.clientY);
    else if (!e.target.closest('#tract')) clear();
  });
  document.addEventListener('focusin', e => {
    if (e.target.matches('button[data-tip]')) center(e.target);
    else clear();
  });
  picker.addEventListener('change', () => {
    const mark = document.getElementById(picker.value);
    if (mark) center(mark);
    else clear();
  });
  document.addEventListener('keydown', e => { if (e.key === 'Escape') clear(); });
  window.addEventListener('scroll', clear, {passive:true});
  window.addEventListener('resize', clear);
})();
