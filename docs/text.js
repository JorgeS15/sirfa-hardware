// Texts of the page in English and Portuguese. Elements with data-t="key" get TEXT[lang][key].
const TEXT = {
  en: {
    boards: 'Boards in 3D', simulator: 'Simulator', budget: 'RF budget', title: 'SIRFA reader boards', loading: 'Loading the 3D model…',
    help: 'Drag to rotate, scroll or pinch to zoom, right-drag or use two fingers to move. Click a part to identify it.',
    show: 'Show', full: 'Full assembly', nocover: 'Without cover', nodisplay: 'Without display', mb: 'Motherboard', rf: 'RF board', onbase: 'RF board on its base', base: 'Aluminium base', cover: 'Printed cover', spacers: 'Board spacers', posts: 'Display spacers', layers: 'Layers', display: 'Display', parts: 'Components',
    gap: 'Separate the boards', view: 'View', iso: 'Perspective', side: 'Side', top: 'Top', bottom: 'Bottom', files: 'Schematics and PCB files on GitHub',
    canvas: '3D view of the boards. Drag or use the arrow keys to rotate, plus and minus to zoom.',
    source: (s) => `Made from the KiCad files of commit ${s.commit} (${s.date}).`,
    missing: (m) => `${m.rf.length + m.mb.length ? `Parts without a 3D model are not shown: ${m.rf.join(', ') || 'none'} on the RF board and ${m.mb.join(', ') || 'none'} on the motherboard. ` : ''}Parts marked as not fitted are left out.`,
    webgl: 'This browser has no WebGL2, which the 3D view needs.', http: (n) => `The 3D model could not be loaded (HTTP ${n}).`, lost: 'The 3D view stopped. Reload the page.',
  },
  pt: {
    boards: 'Placas em 3D', simulator: 'Simulador', budget: 'Balanço RF', title: 'Placas do leitor SIRFA', loading: 'A carregar o modelo 3D…',
    help: 'Arrasta para rodar, usa a roda ou dois dedos para ampliar, e o botão direito ou dois dedos para mover. Clica numa peça para a identificar.',
    show: 'Mostrar', full: 'Conjunto completo', nocover: 'Sem tampa', nodisplay: 'Sem display', mb: 'Placa-mãe', rf: 'Placa RF', onbase: 'Placa RF na base', base: 'Base de alumínio', cover: 'Tampa impressa', spacers: 'Espaçadores das placas', posts: 'Espaçadores do display', layers: 'Camadas', display: 'Display', parts: 'Componentes',
    gap: 'Afastar as placas', view: 'Vista', iso: 'Perspetiva', side: 'Lado', top: 'Cima', bottom: 'Baixo', files: 'Esquemas e PCB no GitHub',
    canvas: 'Vista 3D das placas. Arrasta ou usa as setas para rodar, mais e menos para ampliar.',
    source: (s) => `Feito a partir dos ficheiros KiCad do commit ${s.commit} (${s.date}).`,
    missing: (m) => `${m.rf.length + m.mb.length ? `As peças sem modelo 3D não aparecem: ${m.rf.join(', ') || 'nenhuma'} na placa RF e ${m.mb.join(', ') || 'nenhuma'} na placa-mãe. ` : ''}As peças marcadas para não montar ficam de fora.`,
    webgl: 'Este navegador não tem WebGL2, de que a vista 3D precisa.', http: (n) => `Não foi possível carregar o modelo 3D (HTTP ${n}).`, lost: 'A vista 3D parou. Recarrega a página.',
  },
};

// The choice is shared with the other SIRFA pages on the same site; English comes first.
const saved = () => { try { return localStorage.getItem('sirfa-lang'); } catch { return null; } };
let lang = saved() || 'en';
if (!TEXT[lang]) lang = 'en';

export const text = (key, ...args) => (args.length ? TEXT[lang][key](...args) : TEXT[lang][key]);

// Writes the texts now and each time the button changes the language; after() fills in the rest.
export function translatePage(after) {
  const button = document.querySelector('#lang');
  const write = () => {
    const other = lang === 'pt' ? 'en' : 'pt';
    document.documentElement.lang = lang; document.title = text('title');
    document.querySelectorAll('[data-t]').forEach((e) => { e.textContent = text(e.dataset.t); });
    button.textContent = other.toUpperCase(); button.lang = other;
    button.setAttribute('aria-label', other === 'pt' ? 'Mudar para português' : 'Switch to English');
    after();
  };
  button.addEventListener('click', () => {
    lang = lang === 'pt' ? 'en' : 'pt';
    try { localStorage.setItem('sirfa-lang', lang); } catch { /* private window */ }
    write();
  });
  write();
}
