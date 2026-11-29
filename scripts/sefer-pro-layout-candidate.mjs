function dynamicPagination() {
        const pendingNotes = [];
        const allocatedNotes = new Set();
        function remainderHeight(item) {
          return item.layout.lines.slice(item.startLine || 0).reduce((sum,line)=>sum+line.beforePx+line.heightPx+line.afterPx,0);
        }
        function minimumStart(item) {
          const lines=item.layout.lines; let end=item.startLine || 0, height=0;
          while(end<lines.length) {
            const start=end, st=lines[start].layout || {}, paraIndex=lines[start].paraIndex;
            while(end<lines.length && lines[end].paraIndex===paraIndex) end++;
            const count=st.keepLines ? end-start : Math.min(end-start,st.widowControl===false ? 1 : 2);
            height+=lines.slice(start,start+count).reduce((sum,line)=>sum+line.beforePx+line.heightPx+line.afterPx,0);
            if(count<end-start || !st.keepNext)break;
          }
          return height;
        }
        curPage.noteItems=[];curPage.noteAnchorIndex=-1;
        function candidateNotes(ids) {
          const items=curPage.noteItems.slice(); let anchor=curPage.noteAnchorIndex;
          for(const fid of new Set(ids)) {
            let index=items.findIndex(item=>item.fnId===fid);
            if(index<0 && !allocatedNotes.has(fid)) {index=items.length;items.push({fnId:fid,startLine:0,layout:noteLayout(fid,curPage.contentWidthPx)});}
            if(index>=0)anchor=Math.max(anchor,index);
          }
          if(!items.length)return {items,anchor,height:0};
          const last=Math.max(0,anchor);let height=separatorHeightPx;
          for(let index=0;index<=last;index++)height+=index===last ? minimumStart(items[index]) : remainderHeight(items[index]);
          return {items,anchor,height};
        }
        function appendNotePart(item) {
          const note=item.layout, start=item.startLine || 0;
          const separator=curPage.footnotes.length ? 0 : separatorHeightPx;
          const budget=curPage.availHeightPx-curPage.usedBodyH-curPage.usedFnH-separator;
          let height=0,end=start;
          while(end<note.lines.length) {
            const line=note.lines[end], cost=line.beforePx+line.heightPx+line.afterPx;
            if(height+cost>budget+0.01)break;
            height+=cost;end++;
          }
          if(end===start)return false;
          if(end<note.lines.length) {
            const splitPara=note.lines[end].paraIndex;
            let paraStart=end;while(paraStart>start && note.lines[paraStart-1].paraIndex===splitPara)paraStart--;
            let paraEnd=end;while(paraEnd<note.lines.length && note.lines[paraEnd].paraIndex===splitPara)paraEnd++;
            const st=note.lines[end].layout || {};
            if(st.keepLines || (st.widowControl!==false && end-paraStart===1))end=paraStart;
            else if(st.widowControl!==false && paraEnd-end===1 && end-paraStart>2)end--;
            height=note.lines.slice(start,end).reduce((sum,line)=>sum+line.beforePx+line.heightPx+line.afterPx,0);
          }
          if(end===start)return false;
          curPage.footnotes.push({fnId:item.fnId,label:docState.fnSeqMap[item.fnId],isContinuation:start>0,startLine:start,endLine:end,totalLines:note.lines.length,lines:note.lines.slice(start,end)});
          curPage.usedFnH+=separator+height;item.startLine=end;return true;
        }
        function finishCurrentPage() {
          curPage.usedFnH=0;curPage.footnotes=[];pendingNotes.length=0;
          for(const originalItem of curPage.noteItems) {
            const item={...originalItem};
            if(!pendingNotes.length)appendNotePart(item);
            if(item.startLine<item.layout.lines.length)pendingNotes.push(item);
          }
          // An authored line taller than a whole page must still make progress.
          if(!curPage.usedBodyH && !curPage.footnotes.length && pendingNotes.length) {
            const item=pendingNotes[0],start=item.startLine || 0,line=item.layout.lines[start];
            curPage.footnotes.push({fnId:item.fnId,label:docState.fnSeqMap[item.fnId],isContinuation:start>0,startLine:start,endLine:start+1,totalLines:item.layout.lines.length,lines:[line]});
            curPage.usedFnH=separatorHeightPx+line.beforePx+line.heightPx+line.afterPx;item.startLine++;
            if(item.startLine>=item.layout.lines.length)pendingNotes.shift();
          }
        }
        function beginNextPage() {
          finishCurrentPage();curPage=makeNewPage();curPage.noteItems=pendingNotes.splice(0);curPage.noteAnchorIndex=-1;
          curPage.usedFnH=candidateNotes([]).height;
        }
        function protection(pIdx,lIdx,wrapped,beforeCost,chain) {
          let height=beforeCost,ids=[],start=lIdx, current=wrapped, index=pIdx;
          while(true) {
            const st=current.styleObj;
            const remaining=current.lines.length-start;
            let count=1;
            if((chain && (st.keepNext || st.keepLines)) || st.keepLines)count=remaining;
            else if(st.widowControl!==false && remaining>1 && (start===0 || remaining===2))count=2;
            for(let i=start;i<start+count;i++) {const line=current.lines[i];height+=line.heightPx+(line.isLast?current.afterPx:0);ids.push(...line.fnIds);}
            if(!chain || !st.keepNext || start+count<current.lines.length || index+1>=docState.paragraphs.length || docState.paragraphs[index].sectBreakAfter)break;
            const following=docState.paragraphs[++index];if(following.pageBreakBefore)break;
            const next=wrapParagraphIntoLines(following,index,curPage.contentWidthPx);
            height+=Math.max(0,next.beforePx-current.afterPx);current=next;start=0;
          }
          return {height,ids};
        }
        for(let pIdx=0;pIdx<docState.paragraphs.length;pIdx++) {
          const para=docState.paragraphs[pIdx],wrapped=wrapParagraphIntoLines(para,pIdx,curPage.contentWidthPx),st=wrapped.styleObj;
          if(para.pageBreakBefore && (curPage.usedBodyH || curPage.noteItems.length))beginNextPage();
          let activeSlice=null;
          for(let lIdx=0;lIdx<wrapped.lines.length;lIdx++) {
            const line=wrapped.lines[lIdx];let beforeCost=lIdx===0?Math.max(0,wrapped.beforePx-curPage.trailingAfterPx):0;
            let guard=0;
            while(true) {
              let protectedBlock=protection(pIdx,lIdx,wrapped,beforeCost,LAYOUT_KEEP_CHAINS);
              let proposed=candidateNotes(protectedBlock.ids);
              if(protectedBlock.height+proposed.height>curPage.availHeightPx && LAYOUT_KEEP_CHAINS) {protectedBlock=protection(pIdx,lIdx,wrapped,beforeCost,false);proposed=candidateNotes(protectedBlock.ids);}
              if(curPage.usedBodyH+protectedBlock.height+proposed.height<=curPage.availHeightPx+0.01 || (!curPage.usedBodyH && !curPage.noteItems.length) || ++guard>100)break;
              beginNextPage();activeSlice=null;beforeCost=lIdx===0?wrapped.beforePx:0;
            }
            const actual=candidateNotes(line.fnIds);curPage.noteItems=actual.items;curPage.noteAnchorIndex=actual.anchor;curPage.usedFnH=actual.height;
            for(const fid of line.fnIds)allocatedNotes.add(fid);
            if(!activeSlice) {
              activeSlice={paraIdx:pIdx,style:para.style,jc:st.jc,rtlPara:!!st.rtlPara,isTableRow:!!para.isTableRow,isStart:lIdx===0,isEnd:line.isLast,beforePx:beforeCost,afterPx:line.isLast?wrapped.afterPx:0,lineHeightPx:line.heightPx,layout:st,atoms:[]};curPage.slices.push(activeSlice);
              if(lIdx===0)for(const bookmark of wrapped.bookmarks)docState.bookmarkPageMap[bookmark]=curPage.pageIndex+1;
            }
            activeSlice.atoms.push(...line.atoms);
            if(para.style==='BookContents') {if(!activeSlice.tocLines)activeSlice.tocLines=[];activeSlice.tocLines.push({atoms:line.atoms,heightPx:line.heightPx});}
            if(line.isLast){activeSlice.isEnd=true;activeSlice.afterPx=wrapped.afterPx;}
            const afterCost=line.isLast?wrapped.afterPx:0;curPage.usedBodyH+=beforeCost+line.heightPx+afterCost;curPage.trailingAfterPx=afterCost;
          }
          if(para.sectBreakAfter && pIdx<docState.paragraphs.length-1) {
            finishCurrentPage();while(pendingNotes.length){curPage=makeNewPage();curPage.noteItems=pendingNotes.splice(0);curPage.noteAnchorIndex=-1;finishCurrentPage();}
            const nextSection=sections[sectionIdx+1] || {},continuous=nextSection.type==='continuous';
            if(!continuous && (nextSection.type==='oddPage' || nextSection.type==='evenPage')) {const desiredOdd=nextSection.type==='oddPage';if(((pages.length+1)%2===1)!==desiredOdd)makeNewPage();}
            sectionIdx++;sectionPageIndex=0;if(nextSection.pageNumberStart!=null)nextPageNumber=nextSection.pageNumberStart;
            if(!continuous){curPage=makeNewPage();curPage.noteItems=[];curPage.noteAnchorIndex=-1;}
          }
        }
        finishCurrentPage();while(pendingNotes.length){curPage=makeNewPage();curPage.noteItems=pendingNotes.splice(0);curPage.noteAnchorIndex=-1;finishCurrentPage();}
}
export function patchDynamicPagination(html,{chains=false}={}) {
 const start=html.indexOf('        const pendingNotes = [];'),end=html.indexOf("        if (docState.footnoteConfig.numberingMode === 'restartPage')",start);
 if(start<0||end<0)throw new Error('Missing pagination engine boundary');
 const body=dynamicPagination.toString().slice(dynamicPagination.toString().indexOf('{')+1,-1).replaceAll('LAYOUT_KEEP_CHAINS',String(chains));
 return html.slice(0,start)+body+'\n'+html.slice(end);
}
