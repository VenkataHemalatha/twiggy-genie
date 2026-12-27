import {useState} from 'react';
import AccountPage from './features/account/AccountPage';
import AuthPage from './features/auth/AuthPage';
import {useAuthStore} from './features/auth/authStore';
import CommercePage from './features/commerce/CommercePage';
import GeniePage from './features/genie/GeniePage';
import OrdersPage from './features/genie/OrdersPage';
import SystemStatus from './components/system/SystemStatus';
import './features/genie/genie.css';
const tabs=['Genie','Explore food','Orders','Account','System'] as const;
export default function App(){const user=useAuthStore(s=>s.user);const token=useAuthStore(s=>s.token);if(!user||!token)return <AuthPage/>;return <Workspace key={user.id+token}/>;}
function Workspace(){const [tab,setTab]=useState<typeof tabs[number]>('Genie');const user=useAuthStore(s=>s.user);return <div className="genie-shell"><nav className="genie-nav" aria-label="Main navigation"><div className="genie-brand"><span>✦</span><div>Twiggy <b>Genie</b><small>Food, made personal</small></div></div>{tabs.map(t=><button key={t} aria-current={tab===t?'page':undefined} onClick={()=>setTab(t)}>{t}</button>)}<div className="genie-nav-user">{user?.full_name}<small>Simulated food commerce</small></div></nav><main className="genie-main"><div hidden={tab!=='Genie'}><GeniePage/></div>{tab==='Explore food'&&<CommercePage/>}{tab==='Orders'&&<OrdersPage/>}{tab==='Account'&&<AccountPage/>}{tab==='System'&&<section className="genie-page"><h2>System status</h2><SystemStatus/></section>}</main></div>;}
