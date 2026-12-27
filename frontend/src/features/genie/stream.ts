export type Turn = {action:'chat';message:string}|{action:'approve';confirmation_id:string;approval_stage:1|2}|{action:'reject';confirmation_id:string};
export type Item={id:string;dish_id:string;dish_name:string;quantity:number;line_total:number;allergen_snapshot:string[]};
export type Cart={items:Item[];total_amount:number;default_budget:number;budget_limit:number|null;eta_minutes:number|null;address?:{label:string;address_line1:string;city:string}|null};
export type Preview={id:string;total_amount:number;eta_minutes:number;expires_at:string;requires_reconfirmation:boolean;cart_snapshot:Cart};
export type Dish={id:string;name:string;price:number;rating:number;veg_type:string;jain_friendly?:boolean;allergens:string[];eligible:boolean;spice_level:number};
export type Restaurant={id:string;name:string;cuisine:string;rating:number;eta_minutes:number|null};
export type Event={type:'text';text:string}|{type:'error';message:string}|{type:'done'}|{type:'approval';preview:Preview;stage:1|2;text:string}|{type:'tool_start';name:string;arguments?:unknown}|{type:'tool_result';name:string;ok:boolean;result?:unknown};
export async function readEvents(body:ReadableStream<Uint8Array>,emit:(event:Event)=>void){
 const reader=body.getReader();const decoder=new TextDecoder();let buffer='';let done=false;
 function frame(value:string){const data=value.split(/\r?\n/).filter(l=>l.startsWith('data:')).map(l=>l.slice(5).replace(/^ /,'')).join('\n');if(!data)return;const event=JSON.parse(data) as Event;if(!event||typeof event.type!=='string')throw new Error('Invalid stream event');if(event.type==='done')done=true;emit(event);}
 try{while(true){const chunk=await reader.read();if(chunk.done)break;buffer+=decoder.decode(chunk.value,{stream:true});let match;while((match=/\r?\n\r?\n/.exec(buffer))!==null){frame(buffer.slice(0,match.index));buffer=buffer.slice(match.index+match[0].length);}if(buffer.length>2_000_000)throw new Error('Stream frame too large');}buffer+=decoder.decode();if(buffer.trim())frame(buffer);if(!done)throw new Error('Response interrupted. Check cart and orders before retrying.');}finally{await reader.cancel().catch(()=>{});reader.releaseLock();}
}
export function resultRows(value:unknown):unknown[]{if(Array.isArray(value))return value;if(value&&typeof value==='object'&&'result' in value&&Array.isArray(value.result))return value.result;return [];}
export const money=(value:number)=>new Intl.NumberFormat('en-IN',{style:'currency',currency:'INR'}).format(value);
