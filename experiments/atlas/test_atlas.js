// Offline JS DOM unit harness; no external package or browser required.
const fs = require('node:fs');
const vm = require('node:vm');
const assert = require('node:assert/strict');
const path = require('node:path');
const html = fs.readFileSync(path.join(__dirname, 'evidence-atlas.html'), 'utf8');
const data = html.split('<script type="application/json" id="evidence">')[1].split('</script>')[0];
const script = html.split('<script>')[1].split('</script>')[0];
class Element {
  constructor(tag) {this.tagName=tag;this._text='';this.children=[];this.style={};this.handlers={};this.className='';this.value='';}
  set textContent(v){this._text=String(v);this.children=[];}
  get textContent(){return this._text+this.children.map(c=>c.textContent).join(' ');}
  append(...args){this.children.push(...args);}
  replaceChildren(...args){this.children=[...args];this._text='';}
  addEventListener(name,fn){this.handlers[name]=fn;}
}
const elements={};
for (const id of ['evidence','case','prompt','intent','choice','eligible','schedule','pair','mapping','cost']) elements[id]=new Element(id);
elements.evidence.textContent=data;
const document={getElementById:(id)=>elements[id],createElement:(tag)=>new Element(tag)};
vm.runInNewContext(script,{document,JSON,Math,Object});
assert.equal(elements.case.children.length,16);
function choose(id){elements.case.value=id;elements.case.handlers.change();}
choose('c01');assert.equal(elements.choice.textContent,'alpha');assert.match(elements.pair.textContent,/Verified fictional effect/);assert.match(elements.pair.textContent,/No fictional effect/);
choose('c07');assert.equal((elements.pair.textContent.match(/No fictional effect/g)||[]).length,2);
choose('a01');assert.equal(elements.choice.textContent,'clarify');assert.match(elements.pair.textContent,/No fictional effect/);
assert.equal(elements.mapping.children.length,4);assert.equal(elements.cost.children.length,2);
assert(!html.includes('<script src=')&&!html.includes('<iframe')&&!script.includes('fetch('));
console.log('Offline atlas: 16 options, dynamic paired outcomes, mapping and cost bars, no network-loading markup.');
