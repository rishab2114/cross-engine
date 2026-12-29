function diagnose(design, priorAtoms, scope, archive) {
  const STOP = new Set("about according after also among analysis and are based been before being both can could during each for from had has have how into its may methods model models more most new other over paper results same such than that the their them then there these they this those through two under use used using was were what when where which while will with would".split(" "));
  const CUES = {
    method: /\b(using|estimated|estimation|model(?:ed|ing|ling)?|algorithm|simulation|regression|survey(?:ed)?|optimization|optimisation|discrete choice)\b/i,
    purpose: /\b(aim|goal|objective|purpose|investigat\w+|examin\w+|understand)\b/i,
    outcome: /\b(effect|impact|ridership|cost|growth|duration|performance|uncertainty|speed|travel time|demand|outcome)\b/i,
    evaluation: /\b(benchmark|comparison|compar(?:e|ed|ing)|validation|error|accuracy|out.of.sample|sensitivity|control group)\b/i,
    condition: /\b(under|conditional|assuming|sample|period|during|limited to)\b/i,
  };
  const words = (s) => new Set((s.toLowerCase().match(/[\p{L}\p{N}]{3,}/gu) || []).filter(x => !STOP.has(x)));
  function similarity(a, b) {
    if (!(a.size && b.size)) return 0;
    let overlap = 0;
    for (const x of a) if (b.has(x)) overlap++;
    return overlap / Math.sqrt(a.size * b.size);
  }
  function take(s, a, b) { return Array.from(s).slice(a, b).join(""); }
  function length(s) { return Array.from(s).length; }
  function spans(text) {
    return [...text.matchAll(/[^.!?]+(?:[.!?]+(?=\s|$)|$)/gu)]
      .map(m => {
        const leading = m[0].length - m[0].trimStart().length;
        const start = length(text.slice(0, m.index + leading));
        return [start, start + length(m[0].trim())];
      }).filter(([a,b]) => b > a);
  }
  const byWork = new Map();
  for (const row of scope) {
    if (!byWork.has(row.work)) byWork.set(row.work, []);
    byWork.get(row.work).push(row);
  }
  function unit(paper, range, seedType = "") {
    const [start, end] = range;
    if (end - start > 500) return null;
    const evidence = take(paper.abstract, start, end);
    const facets = Object.fromEntries(Object.entries(CUES).map(([k, regex]) => [k, regex.test(evidence)]));
    const qualifier = (byWork.get(paper.id) || []).flatMap(r => r.qualifiers)
      .filter(([a, b]) => a >= start && b <= end);
    const predicateCandidates = (byWork.get(paper.id) || []).flatMap(r => r.candidates)
      .filter(r => [r.arguments[0],r.arguments[1],r.arguments[2]].every(([a,b]) => a >= start && b <= end));
    return {
      field: paper.field, source: paper.id, offsets: range, evidence, seedType,
      facets, qualifiers: qualifier, candidatePredicateCount: predicateCandidates.length,
      termSet: words(evidence),
    };
  }
  function best(units) {
    return units.filter(Boolean).sort((a,b) =>
      Number(b.facets.method)-Number(a.facets.method) ||
      Number(b.seedType === "method")-Number(a.seedType === "method") ||
      a.offsets[0]-b.offsets[0])[0] || null;
  }
  function represent(paper) {
    const sentences = spans(paper.abstract);
    const quotes = (priorAtoms[paper.id] || []).flatMap(atom => {
      const start = paper.abstract.indexOf(atom.span);
      if (start < 0) throw Error("Quote missing from " + paper.id);
      const a = length(paper.abstract.slice(0,start));
      return [{offsets:[a,a+length(atom.span)],type:atom.type}];
    });
    const plain = best(sentences.map(s => unit(paper,s)));
    const quote = best(quotes.map(q => unit(paper,q.offsets,q.type)));
    if (!quote) return {plain,quote,context:null};
    const [start,end] = quote.offsets;
    const envelopes = (byWork.get(paper.id) || []).map(r=>r.parent)
      .concat(sentences).filter(([a,b]) => a <= start && b >= end && b-a <= 500)
      .sort((a,b) => (a[1]-a[0]) - (b[1]-b[0]) || a[0]-b[0]);
    return {plain,quote,context:unit(paper,envelopes[0] || quote.offsets,quote.seedType)};
  }
  const papers = design.questions.flatMap(q => q.papers.map(p=>({...p,field:q.field,qid:q.qid})));
  const lookup = new Map(papers.map(p=>[p.id,p]));
  const views = new Map(papers.map(p=>[p.id,represent(p)]));
  const archiveTerms = archive.map(x=>({id:x.idea_id, words:words(x.hypothesis || ""), hypothesis:x.hypothesis || ""}));
  function nearest(terms) {
    let best = null;
    for (const row of archiveTerms) {
      const score = similarity(terms,row.words);
      if (score > 0 && (!best || score > best.score || (score === best.score && row.id < best.id))) {
        best = {id:row.id,score,hypothesis:row.hypothesis};
      }
    }
    return best;
  }
  const armSettings = [
    ["passage","plain",false], ["existing_quote","quote",false],
    ["contextual_quote","context",false], ["role_alignment","context",true],
  ];
  function emit(pair, mode, qid) {
    const {donor,target,score} = pair;
    const key = donor.source + ">" + target.source;
    for (const unit of [donor,target]) {
      if (unit.evidence !== take(lookup.get(unit.source).abstract,...unit.offsets) || length(unit.evidence) > 500) throw Error("Source offset drift");
    }
    const clean = ({termSet,...item})=>item;
    return {
      qid,key,mode,score,donor:clean(donor),target:clean(target),
      question_prompt: "Propose one question that tests a transfer from the donor to the target. Identify the donor operation and a target outcome from the passages if available. Name a comparator and an outcome measure, and mark unsupported assumptions as unknown. Preserve speculative proposals even if the mechanism is unclear.",
      archived_analogue:nearest(new Set([...donor.termSet,...target.termSet])),
    };
  }
  let state = 73;
  const random = () => ((state = (Math.imul(state,1664525)+1013904223)>>>0) / 4294967296);
  const rows={};
  for (const [name,kind,useRoles] of armSettings) {
    rows[name]=[];
    for (const q of design.questions) {
      const pairs=[];
      for (const t of q.papers) {
        const target=views.get(t.id)[kind];
        if (!target) continue;
        for (const d of papers) {
          if (d.field===q.field) continue;
          const donor=views.get(d.id)[kind];
          if (!donor || !target.termSet.size || !donor.termSet.size) continue;
          const lexical=similarity(target.termSet,donor.termSet);
          const roleBonus=Number(donor.facets.method && target.facets.outcome)*0.2
            + Number(target.facets.purpose && donor.facets.method)*0.1
            + Number(target.facets.evaluation || donor.facets.evaluation)*0.05;
          pairs.push({donor,target,score:lexical+(useRoles?roleBonus:0)});
        }
      }
      pairs.sort((a,b)=>b.score-a.score || a.target.source.localeCompare(b.target.source) || a.donor.source.localeCompare(b.donor.source));
      const selected=pairs.slice(0,useRoles?2:3);
      if (useRoles && pairs.length>2) selected.push(pairs[2+Math.floor(random()*(pairs.length-2))]);
      selected.forEach((p,i)=>rows[name].push(emit(p,useRoles&&i===2?"explore":"ranked",q.qid)));
    }
  }
  const summary={};
  for (const [arm,batch] of Object.entries(rows)) {
    summary[arm]={
      records:batch.length, packets:new Set(batch.map(r=>r.qid)).size,
      unique_sources:new Set(batch.flatMap(r=>[r.donor.source,r.target.source])).size,
      method_and_outcome:batch.filter(r=>r.donor.facets.method&&r.target.facets.outcome).length,
      evaluation_cue:batch.filter(r=>r.donor.facets.evaluation||r.target.facets.evaluation).length,
      scope_qualifier:batch.filter(r=>r.donor.qualifiers.length||r.target.qualifiers.length).length,
      cross_field:batch.filter(r=>r.donor.field!==r.target.field).length,
      mean_context_chars:batch.reduce((s,r)=>s+length(r.donor.evidence)+length(r.target.evidence),0)/Math.max(batch.length,1),
      same_pair_as_existing_quote:batch.filter(r=>rows.existing_quote.some(o=>o.qid===r.qid&&o.key===r.key)).length,
    };
  }
  return {summary,rows};
}

export { diagnose };
if (typeof process !== "undefined" && process.argv[1] && import.meta.url === (await import("node:url")).pathToFileURL(process.argv[1]).href) {
  const {readFileSync,writeFileSync}=await import("node:fs");
  const [designPath,atomsPath,scopePath,archivePath,outputPath]=process.argv.slice(2);
  if (!outputPath) throw Error("Usage: node diagnose.mjs design.json atoms.json scope.jsonl archive.jsonl output.json");
  const json=(p)=> JSON.parse(readFileSync(p,"utf8"));
  const jsonl=(p)=> readFileSync(p,"utf8").trim().split("\n").map(JSON.parse);
  const inputs=[json(designPath),json(atomsPath),jsonl(scopePath),jsonl(archivePath)];
  const output=JSON.stringify(diagnose(...inputs),null,2);
  if (output!==JSON.stringify(diagnose(...inputs),null,2)) throw Error("Replay mismatch");
  writeFileSync(outputPath,output+"\n",{flag:"wx"});
}
