// Keeps the page smooth while pictures are worked out.
import { Eye, smoothMidline } from './model.js';
import { makeAlphabet, byLetter, unpack } from './make.js';
let params, eyes = {};
onmessage = ({ data }) => {
  if (data.params) { params = data.params; return; }
  if (data.make) { // 26 symbols for an implant with broken electrodes
    const set = makeAlphabet(Object.values(params), data.shapes.map(unpack), data.make);
    postMessage({ id: data.id, pictures: set && byLetter(set, data.latin.map(p => p.map((v, e) => data.make[e] ? v : 0))) });
    return;
  }
  const eye = eyes[data.eye] ??= new Eye(params[data.eye]);
  postMessage({ id: data.id, pictures: data.patterns.map(p => smoothMidline(eye.see(p))) });
};
