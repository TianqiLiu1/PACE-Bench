const reducedMotion = window.matchMedia('(prefers-reduced-motion: reduce)');
function transitionContent(element) {
  if (!reducedMotion.matches) {
    element.animate([{opacity:0.55,transform:'translateY(3px)'},{opacity:1,transform:'translateY(0)'}],
      {duration:190,easing:'ease-out'});
  }
}

const stages = {
  l0: {
    title: "Conclusive violations only",
    body: "A complete inspected scope can establish that an explicit acceptance constraint is violated. Otherwise evaluation continues. Name presence alone never earns behavioral credit.",
    flow: "Input: frozen contract + reconstructed patch → Output: Missing or defer"
  },
  l1: {
    title: "Bounded evidence localization",
    body: "The localizer retrieves candidate changes and the call or registration edges needed to make behavior reachable. Unchanged base code supplies context, while one narrow structural condition can be established directly.",
    flow: "Input: candidate changes + graph context → Output: cited evidence package"
  },
  l2: {
    title: "Criterion-by-criterion judgment",
    body: "The semantic judge evaluates the frozen criterion IDs against the located evidence and accepts equivalent implementations. Fixed rules turn the cited checklist into Covered, Partial, or Missing.",
    flow: "Input: frozen criteria + evidence package → Output: weighted case score"
  }
};

const panel = document.getElementById("stage-panel");
const tabs = document.querySelectorAll(".stage-tab");
tabs.forEach((tab) => {
  tab.addEventListener("click", () => {
    tabs.forEach((item) => {
      const active = item === tab;
      item.classList.toggle("active", active);
      item.setAttribute("aria-selected", String(active));
    });
    const stage = stages[tab.dataset.stage];
    panel.replaceChildren();
    const heading = document.createElement("strong");
    heading.textContent = stage.title;
    const body = document.createElement("p");
    body.textContent = stage.body;
    const flow = document.createElement("span");
    flow.textContent = stage.flow;
    panel.append(heading, body, flow);
    transitionContent(panel);
  });
});

if ('IntersectionObserver' in window && !reducedMotion.matches) {
  const observer = new IntersectionObserver((entries) => {
    entries.forEach((entry) => {
      if (entry.isIntersecting) {
        entry.target.classList.add('revealed');
        observer.unobserve(entry.target);
      }
    });
  }, {threshold:0.06});
  document.querySelectorAll('.section > .section-head, .evidence-view, .context-grid, .example-workbench').forEach((element) => {
    element.classList.add('reveal-ready');
    observer.observe(element);
  });
}

const copy = document.getElementById("copy-citation");
copy.addEventListener("click", async () => {
  const citation = document.getElementById("citation-text").textContent;
  try {
    await navigator.clipboard.writeText(citation);
    copy.textContent = "Copied";
    setTimeout(() => { copy.textContent = "Copy BibTeX"; }, 1800);
  } catch {
    copy.textContent = "Select text to copy";
  }
});

tabs.forEach((tab, index) => {
  tab.id = `stage-${tab.dataset.stage}`;
  tab.tabIndex = index === 0 ? 0 : -1;
  tab.setAttribute("aria-controls", "stage-panel");
  tab.addEventListener("click", () => {
    tabs.forEach((item) => { item.tabIndex = item === tab ? 0 : -1; });
    panel.setAttribute("aria-labelledby", tab.id);
  });
  tab.addEventListener("keydown", (event) => {
    let next;
    if (event.key === "ArrowRight") next = (index + 1) % tabs.length;
    else if (event.key === "ArrowLeft") next = (index + tabs.length - 1) % tabs.length;
    else if (event.key === "Home") next = 0;
    else if (event.key === "End") next = tabs.length - 1;
    else return;
    event.preventDefault();
    tabs[next].focus();
    tabs[next].click();
  });
});
panel.setAttribute("aria-labelledby", tabs[0].id);

document.querySelectorAll('table.leaderboard, table.agreement-table').forEach((table) => {
  const headers = [...table.querySelectorAll('thead th')].map((cell) => cell.textContent.trim());
  table.querySelectorAll('tbody tr:not(.group-row)').forEach((row) => {
    row.querySelectorAll('td').forEach((cell, index) => {
      cell.dataset.label = headers[index + 1] || '';
    });
  });
});

const viewer = document.getElementById('figure-viewer');
const viewerStage = viewer.querySelector('.figure-viewer-stage');
const viewerImage = document.getElementById('figure-viewer-image');
const zoomLabel = document.getElementById('figure-zoom-label');
let fitWidth = 0;
let zoom = 1;

function renderFigureZoom() {
  viewerImage.style.width = `${Math.round(fitWidth * zoom)}px`;
  zoomLabel.textContent = `${Math.round(zoom * 100)}%`;
}

function openFigure(image) {
  if (typeof viewer.showModal === 'function') viewer.showModal();
  else viewer.setAttribute('open', '');
  viewerImage.src = image.currentSrc || image.src;
  viewerImage.alt = image.alt;
  fitWidth = Math.min(image.naturalWidth, viewerStage.clientWidth - 24);
  zoom = 1;
  renderFigureZoom();
  viewerStage.scrollTo(0, 0);
}

document.querySelectorAll('.paper-figure img, .origin-profile img').forEach((image) => {
  const link = image.closest('a');
  if (link) link.addEventListener('click', (event) => {
    event.preventDefault();
    openFigure(image);
  });
  else {
    image.tabIndex = 0;
    image.setAttribute('role', 'button');
    image.setAttribute('aria-label', `Enlarge ${image.alt}`);
    image.addEventListener('click', () => openFigure(image));
    image.addEventListener('keydown', (event) => {
      if (event.key === 'Enter' || event.key === ' ') {
        event.preventDefault();
        openFigure(image);
      }
    });
  }
});

document.getElementById('figure-zoom-in').addEventListener('click', () => {
  zoom = Math.min(6, zoom * 1.5);
  renderFigureZoom();
});
document.getElementById('figure-zoom-out').addEventListener('click', () => {
  zoom = Math.max(0.6, zoom / 1.5);
  renderFigureZoom();
});
document.getElementById('figure-zoom-reset').addEventListener('click', () => {
  zoom = 1;
  renderFigureZoom();
  viewerStage.scrollTo(0, 0);
});
document.getElementById('figure-zoom-close').addEventListener('click', () => {
  if (typeof viewer.close === 'function') viewer.close();
  else viewer.removeAttribute('open');
});

// Required customer behavior from the anonymized real task's PRD.
const customerScenarios = {
  unclaimed: {action:'Claim your base benefit', customer:'On the campaign page, the base benefit has not been claimed.', contract:'urgeClaimType = base', evidence:'The state branch must reach conversion with the base-only claim scope.', points:'PRD behavior matrix · scope semantics: CP-11'},
  claimed: {action:'Use your benefits', customer:'On the campaign page, the base benefit has already been claimed.', contract:'urgeUseType = all', evidence:'Conversion must include both benefit categories, rather than follow-up benefits alone.', points:'PRD behavior matrix · scope semantics: CP-11'},
  usable: {action:'Show available benefits', customer:'The usable-only display option is enabled.', contract:'onlyUrgeUseAvailable = true', evidence:'The shared filter must run on the actual new-source conversion path.', points:'Shared filtering: CP-09 and CP-10'}
};
document.querySelectorAll('.scenario-choice').forEach(button => {
  button.addEventListener('click', () => {
    document.querySelectorAll('.scenario-choice').forEach(item => {
      const active = item === button;
      item.classList.toggle('active', active);
      item.setAttribute('aria-pressed', String(active));
    });
    const scene = customerScenarios[button.dataset.scenario];
    Object.entries(scene).forEach(([key, text]) => {
      document.getElementById(`scenario-${key}`).textContent = text;
    });
    transitionContent(document.querySelector('.scenario-scene'));
  });
});
