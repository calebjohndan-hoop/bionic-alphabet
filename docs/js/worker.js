// Keeps the page smooth while pictures are worked out.
import { Eye, smoothMidline } from './model.js';
let params, eyes = {};
onmessage = ({ data }) => {
  if (data.params) { params = data.params; return; }
  const eye = eyes[data.eye] ??= new Eye(params[data.eye]);
  postMessage({ id: data.id, pictures: data.patterns.map(p => smoothMidline(eye.see(p))) });
};
