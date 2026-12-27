import { useEffect, useState } from "react";
import { accountApi, getErrorMessage, getAddresses } from "../../api/account";
import { useAuthStore } from "../auth/authStore";
import type { Address } from "../../types/account";

type Restaurant = {id:string; name:string; cuisine:string; rating:number; eta_minutes:number|null};
type Dish = {eligible:boolean; jain_friendly:boolean; spice_level:number; rating:number; restaurant_id:string;id:string; name:string; price:number; veg_type:string; allergens:string[]};
type Item = {id:string; dish_name:string; quantity:number; line_total:number};
type Cart = {items:Item[]; total_amount:number; default_budget:number; budget_limit:number|null; address:Address|null};
type Preview = {id:string; total_amount:number; eta_minutes:number; expires_at:string; requires_reconfirmation:boolean; cart_snapshot:Cart};
type Order = {id:string; restaurant_name:string; status:string; total_amount:number; events?:{sequence_no:number; status:string}[]};
const money = (n:number) => `₹${Number(n).toFixed(2)}`;
const button = "rounded-lg border border-slate-300 px-3 py-2 disabled:opacity-40";
const panel = "rounded-xl border bg-white p-4 space-y-3";

export default function CommercePage() {
  const token = useAuthStore(s=>s.token);
  const [restaurants,setRestaurants]=useState<Restaurant[]>([]);
  const [menu,setMenu]=useState<Dish[]>([]);
  const [selected,setSelected]=useState("");
  const [dishQuery,setDishQuery]=useState("");
  const [diet,setDiet]=useState("");
  const [query,setQuery]=useState("");
  const [cuisine,setCuisine]=useState("");
  const [price,setPrice]=useState("");
  const [rating,setRating]=useState("");
  const [eta,setEta]=useState("");
  const [cart,setCart]=useState<Cart|null>(null);
  const [addresses,setAddresses]=useState<Address[]>([]);
  const [budget,setBudget]=useState("");
  const [preview,setPreview]=useState<Preview|null>(null);
  const [now,setNow]=useState(Date.now);
  useEffect(()=>{const timer=setInterval(()=>setNow(Date.now()),1000);return()=>clearInterval(timer);},[]);
  const [orders,setOrders]=useState<Order[]>([]);
  const [tracked,setTracked]=useState<Order|null>(null);
  const [error,setError]=useState("");
  const [busy,setBusy]=useState(false);
  async function run(action:()=>Promise<void>) {setBusy(true);setError("");try{await action();}catch(e){setError(getErrorMessage(e));}finally{setBusy(false);}}
  async function refresh() {const [c,o,a]=await Promise.all([accountApi.get<Cart>("/cart"),accountApi.get<Order[]>("/orders"),getAddresses()]);setCart(c.data);setOrders(o.data);setAddresses(a);}
  useEffect(()=>{if(!token)return;let live=true;Promise.all([accountApi.get<Restaurant[]>("/restaurants"),accountApi.get<Cart>("/cart"),accountApi.get<Order[]>("/orders"),getAddresses()]).then(([r,c,o,a])=>{if(live){setRestaurants(r.data);setCart(c.data);setOrders(o.data);setAddresses(a);}}).catch(e=>{if(live)setError(getErrorMessage(e));});return()=>{live=false;};},[token]);
  useEffect(()=>{if(!token)return;const timer=setInterval(()=>{accountApi.get<Order[]>("/orders").then(r=>setOrders(r.data)).catch(()=>{});},3000);return()=>clearInterval(timer);},[token]);
  async function change(method:"post"|"patch"|"delete",path:string,data?:object){setPreview(null);const response=await accountApi.request<Cart>({method,url:path,data});setCart(response.data);}
  if(!token)return null;
  return <section className="genie-explore mx-auto max-w-6xl space-y-5 px-6 py-8">
    <h2 className="text-2xl font-bold">Explore food</h2><p>Simulated ordering. Menu allergen data cannot guarantee absence of cross-contamination.</p>
    {error&&<p role="alert" className="text-red-700">{error}</p>}
    <div className={panel}><h3 className="font-bold">Discover restaurants</h3><div className="flex flex-wrap gap-2">
      <input className={button} aria-label="Restaurant name" placeholder="Restaurant name" value={query} onChange={e=>setQuery(e.target.value)}/>
      <input className={button} aria-label="Cuisine" placeholder="Cuisine" value={cuisine} onChange={e=>setCuisine(e.target.value)}/>
      <input className={button} aria-label="Maximum dish price" type="number" placeholder="Max dish price" value={price} onChange={e=>setPrice(e.target.value)}/>
      <input className={button} aria-label="Minimum rating" type="number" placeholder="Min rating" value={rating} onChange={e=>setRating(e.target.value)}/>
      <input className={button} aria-label="Maximum ETA" type="number" placeholder="Max ETA (min)" value={eta} onChange={e=>setEta(e.target.value)}/>
      <button className={button} disabled={busy} onClick={()=>void run(async()=>{await refresh();setRestaurants((await accountApi.get<Restaurant[]>("/restaurants",{params:{q:query,cuisine,max_price:price||undefined,min_rating:rating||undefined,max_eta:eta||undefined}})).data);setMenu([]);setSelected("");})}>Search</button></div>
      <div className="flex flex-wrap gap-2"><input aria-label="Dish name" placeholder="Dish name" value={dishQuery} onChange={e=>setDishQuery(e.target.value)}/><select aria-label="Diet filter" value={diet} onChange={e=>setDiet(e.target.value)}><option value="">My profile</option><option value="veg">Vegetarian</option><option value="jain">Jain</option><option value="egg">Egg</option><option value="nonveg">Non-vegetarian</option></select><button className={button} disabled={busy} onClick={()=>void run(async()=>{setMenu((await accountApi.get<Dish[]>("/dishes",{params:{q:dishQuery,max_price:price||undefined,veg_type:diet==="jain"?"veg":diet||undefined}})).data.filter(d=>diet!=="jain"||d.jain_friendly));setSelected("Dish results");})}>Search dishes</button></div><div className="grid gap-2 sm:grid-cols-3">{restaurants.map(r=><button className={button} key={r.id} disabled={busy} onClick={()=>void run(async()=>{setMenu((await accountApi.get<Dish[]>(`/restaurants/${r.id}/menu`,{params:{max_price:price||undefined,veg_type:diet==="jain"?"veg":diet||undefined}})).data.filter(d=>diet!=="jain"||d.jain_friendly));setSelected(r.name);})}>{r.name}<br/>{r.cuisine} · {r.rating} ★ · {r.eta_minutes??"Unknown"} min</button>)}</div>{!restaurants.length&&<p>No matching restaurants.</p>}</div>
    <div className="grid gap-4 lg:grid-cols-2"><div className={panel}><h3 className="font-bold">{selected||"Select a restaurant"}</h3>{menu.map(d=><div key={d.id} className="border-b py-2"><strong>{d.name}</strong> · {money(d.price)}<p>{d.veg_type} · Declared allergens: {d.allergens.join(", ")||"None listed"}</p><button className={button} disabled={busy||!d.eligible} onClick={()=>void run(()=>change("post","/cart/items",{dish_id:d.id,quantity:1}))}>Add to cart</button></div>)}</div>
    <div className={panel}><h3 className="font-bold">Cart</h3>{cart?.items.map(i=><div key={i.id} className="flex flex-wrap items-center gap-2"><span>{i.dish_name} × {i.quantity} · {money(i.line_total)}</span><button className={button} disabled={busy||i.quantity<=1} onClick={()=>void run(()=>change("patch",`/cart/items/${i.id}`,{quantity:i.quantity-1}))}>−</button><button className={button} disabled={busy||i.quantity>=100} onClick={()=>void run(()=>change("patch",`/cart/items/${i.id}`,{quantity:i.quantity+1}))}>+</button><button className={button} disabled={busy} onClick={()=>void run(()=>change("delete",`/cart/items/${i.id}`))}>Remove</button></div>)}
      <p>Total: {money(cart?.total_amount??0)} · Preferred budget: {money(cart?.default_budget??0)}</p><p>Explicit limit: {cart?.budget_limit==null?"None":money(cart.budget_limit)}</p>
      <input className={button} aria-label="Order budget" type="number" min="1" step="0.01" value={budget} placeholder="Optional hard budget" onChange={e=>setBudget(e.target.value)}/><button className={button} disabled={busy} onClick={()=>void run(()=>change("patch","/cart",{budget_limit:budget?Number(budget):null}))}>Set budget</button>
      {cart&&cart.budget_limit!==null&&<p>Remaining hard budget: {money(Math.max(0,cart.budget_limit-cart.total_amount))}</p>}{cart&&cart.total_amount>cart.default_budget&&<p className="genie-budget-warning">Above preferred budget by {money(cart.total_amount-cart.default_budget)}. Preferred budget is advisory.</p>}<select className={button} aria-label="Delivery address" value={cart?.address?.id??""} disabled={busy} onChange={e=>void run(()=>change("patch","/cart",{address_id:e.target.value||null}))}><option value="">Default address</option>{addresses.map(a=><option key={a.id} value={a.id}>{a.label} — {a.city}</option>)}</select>
      <div className="flex gap-2"><button className={button} disabled={busy} onClick={()=>void run(()=>change("delete","/cart"))}>Clear cart</button><button className={button} disabled={busy||!cart?.items.length||(cart.budget_limit!==null&&cart.total_amount>cart.budget_limit)} onClick={()=>void run(async()=>{setPreview((await accountApi.post<Preview>("/orders/preview")).data);})}>Preview order</button></div>
      {preview&&<div className="rounded-lg bg-orange-50 p-4 space-y-2"><h4 className="font-bold">Review order</h4>{preview.cart_snapshot.items.map(i=><p key={i.id}>{i.dish_name} × {i.quantity} — {money(i.line_total)}</p>)}<p>{money(preview.total_amount)} · ETA {preview.eta_minutes} min</p><p>Deliver to {preview.cart_snapshot.address?.label}: {preview.cart_snapshot.address?.address_line1}</p><p>Expires {new Date(preview.expires_at).toLocaleTimeString()}</p><button className={button} disabled={busy||Date.parse(preview.expires_at)<=now} onClick={()=>void run(async()=>{if(preview.requires_reconfirmation){if(!window.confirm(`Additional approval: order total ${money(preview.total_amount)}. Continue?`))return;await accountApi.post("/orders/confirm",{confirmation_id:preview.id,approved:true});}await accountApi.post("/orders",{confirmation_id:preview.id,approved:true});setPreview(null);await refresh();})}>Confirm and place simulated order</button><button className={button} onClick={()=>setPreview(null)}>Reject</button></div>}
    </div></div><div className={panel}><h3 className="font-bold">Order history</h3>{orders.map(o=><div key={o.id} className="flex flex-wrap gap-2 items-center"><span>{o.restaurant_name} · {money(o.total_amount)} · {o.status}</span><button className={button} disabled={busy} onClick={()=>void run(async()=>{setTracked((await accountApi.get<Order>(`/orders/${o.id}`)).data);})}>Track</button>{["PLACED","ACCEPTED"].includes(o.status)&&<button className={button} disabled={busy} onClick={()=>void run(async()=>{if(window.confirm("Cancel this order?")){await accountApi.post(`/orders/${o.id}/cancel`,{});await refresh();setTracked(null);}})}>Cancel</button>}</div>)}{tracked&&<div><strong>Tracking: {tracked.id}</strong>{tracked.events?.map(e=><p key={e.sequence_no}>{e.status}</p>)}</div>}</div>
  </section>;
}
