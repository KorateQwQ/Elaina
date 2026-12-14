import {createRequire} from 'node:module';
import {W,H,mix,ease} from './pose.mjs';
const sharp=createRequire(import.meta.url)('sharp');
export const pad=184;
export const raw={width:W,height:H,channels:4};
const svg=(height,paths)=>Buffer.from(`<svg xmlns="http://www.w3.org/2000/svg" width="${W}" height="${height}">${paths}</svg>`);

// 从起势稿分离头部。鬓发卷内有两小块可见肩膀，需与肩膀一起留在底层。
const silhouette=`M0 0H896V668H792Q784 711 747 691Q736 686 728 654
  Q693 645 647 671 Q676 683 681 704 C651 712 664 762 611 774
  C589 778 564 751 573 738 Q584 715 607 729 C590 747 610 766 624 745
  Q635 721 596 719 Q572 711 589 671 Q601 636 655 633 L662 630
  Q649 631 628 620 Q601 650 511 703 Q493 693 484 700 Q474 689 463 697
  Q454 693 448 700 Q435 699 425 701 Q406 693 391 702 L356 680
  C350 689 345 676 344 675 Q300 655 279 600 Q256 613 249 606 L250 627
  C291 634 325 646 317 692 C310 710 284 709 289 750 C305 755 318 739 309 726
  C333 720 344 760 308 775 C289 786 278 736 240 727 Q218 708 249 670
  Q237 635 201 642 L188 630 Q173 675 134 672 L82 661 L0 649Z
  M131 647 L166 609 L165 630 L171 606 L185 621 Q179 646 141 651Z
  M771 625 Q754 645 750 665 Q777 682 787 659 L781 638Z`;

// 只续画首稿在画框上方截去的发旋。根部宽度、亮暗面与入画切线取自原稿。
const curl=`<g transform="translate(0 ${pad})">
  <path fill="#e8e6e4" stroke="#5f5b70" stroke-width="1.55" d="M119 5 C69 -82 130 -164 221 -157
    C301 -151 357 -63 303 -4 Q290 8 272 -3 C314 -4 293 -87 227 -106
    C162 -126 129 -64 170 5"/>
  <path fill="#9ea0bf" d="M116 0 Q86 -66 132 -110 Q96 -61 116 0Z"/>
  <path fill="#6b8ac4" d="M191 -110 C245 -124 312 -75 307 -27 Q306 -4 281 0
    C312 -21 271 -112 191 -110Z"/>
  <path fill="#f5f3eb" d="M169 -142 Q198 -155 227 -149 Q192 -148 175 -139Z"/>
</g>`;

// 补肩部和领口被原稿发梢挡住的净色。手腕以下整块从首稿取，不参与坐标变换。
const shoulders=`<defs>
  <linearGradient id="arm"><stop stop-color="#edc3b8"/><stop offset=".27" stop-color="#fde9d6"/>
    <stop offset=".54" stop-color="#feecd9"/><stop offset=".78" stop-color="#ffefdc"/><stop offset="1" stop-color="#fae5d3"/></linearGradient>
  <linearGradient id="shade"><stop stop-color="#e2ada4"/><stop offset=".8" stop-color="#dba39e"/></linearGradient>
</defs>
<path fill="url(#arm)" d="M135 680 C134 619 178 593 235 580 L367 577 L393 703 L355 797 L264 812 L157 757Z"/>
<path fill="#dfaaa2" d="M215 727 L245 670 Q256 633 280 602 L255 574 L239 631 L200 713Z"/>
<path fill="url(#shade)" d="M493 585 L684 584 Q787 586 787 665 L762 744 L699 801 L551 806 L511 701Z"/>
<path d="M135 675 Q133 611 211 589 M786 664 Q785 607 726 591" fill="none" stroke="#4e3437" stroke-width="1.9"/>
<path d="M216 716 Q221 744 228 755 Q247 766 268 798 M687 703 Q680 746 651 772 L633 797" fill="none" stroke="#744549" stroke-width="1.6"/>`;

export async function splitLayers(plate) {
  const mask=await sharp(svg(H,`<path fill="white" fill-rule="evenodd" d="${silhouette}"/>`)).ensureAlpha().raw().toBuffer();
  const extended=await sharp(svg(pad,curl)).ensureAlpha().raw().toBuffer();
  const head=Buffer.concat([extended,plate.subarray(0,4*W*800)]);
  const back=Buffer.from(plate);
  const fill=await sharp(svg(H,shoulders)).ensureAlpha().raw().toBuffer();
  const expanded=await sharp(mask,{raw}).extractChannel(3).blur(3.6).raw().toBuffer();
  for(let i=0;i<W*800;i++) {
    const j=4*i,x=i%W,y=Math.floor(i/W),a=mask[j+3];
    const k=j+4*W*pad;
    head[k+3]=Math.round(a*plate[j+3]/255);
    if(y<560){back.writeUInt32LE(0,j);continue;}
    const cut=x>146&&x<190&&y<650?1:ease(1,12,expanded[i]);
    if(!cut)continue;
    const opacity=fill[j+3]/255;
    const coverage=mix(plate[j+3],254*opacity,cut);
    for(let c=0;c<3;c++)back[j+c]=coverage?Math.round(mix(plate[j+c]*plate[j+3],254*opacity*fill[j+c],cut)/coverage):0;
    back[j+3]=Math.round(coverage);
    if(y>606&&y<789&&((x>208&&x<344)||(x>547&&x<703))) {
      // 发卷和肩膀相接的位置有几像素的暖色包边。以冷色发卷与原描线收边。
      const cold=plate[j+2]-plate[j];
      if(cold>1)head[k+3]=Math.max(head[k+3],Math.round(ease(1,10,cold)*plate[j+3]));
      if(x>565&&y>664)head[k+3]=Math.round(head[k+3]*(1-ease(4,30,-cold)*ease(52,127,plate[j+1])));
    }
  }
  // 去掉原位的下颌投影。合成时再根据当前下颌的轮廓投影。
  for(let y=616;y<742;y++)for(let x=295;x<=581;x++) {
    if(x>=380&&x<=521)continue;
    const left=x<449;
    const v=left?669+(x-327)*.58:707-(x-530)*.59;
    const edge=left?1-ease(366,380,x):ease(521,536,x);
    const w=edge*ease(296,322,x)*(1-ease(558,582,x))*(1-ease(16,33,Math.abs(y-v)));
    const j=4*(W*y+x),sample=4*(W*741+(left?337:554));
    for(let c=0;c<3;c++)back[j+c]=Math.round(mix(back[j+c],plate[sample+c],w));
  }
  // 上缘用首稿原有遮挡向上留余量，低头时仅改变其可见范围。
  for(let y=655;y<724;y++)for(let x=363;x<=539;x++) {
    const v=Math.round(mix(708,724,ease(683,724,y)));
    const j=4*(W*y+x),p=4*(W*v+x);
    const w=ease(365,384,x)*(1-ease(516,534,x));
    for(let c=0;c<3;c++)back[j+c]=Math.round(mix(back[j+c],plate[p+c],w));
    back[j+3]=254;
  }
  return {head,back};
}
