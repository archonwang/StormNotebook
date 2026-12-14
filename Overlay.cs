using System;
using System.Drawing;
using System.Windows.Forms;
using System.Runtime.InteropServices;
using System.Web.Script.Serialization;
using System.Threading;
using System.Text;

public class Row {
    public string name,tag,fav,ally,enemy,side;
}
public class PanelData {
    public string title,subtitle;
    public Row[] rows;
    public int seconds;
}
class Overlay:Form {
    [DllImport("user32.dll")] static extern bool SetProcessDPIAware();
    [DllImport("user32.dll")] static extern IntPtr GetForegroundWindow();
    [DllImport("user32.dll")] static extern bool RegisterHotKey(IntPtr w,int id,uint mod,uint key);
    [DllImport("user32.dll")] static extern bool UnregisterHotKey(IntPtr w,int id);
    [DllImport("user32.dll")] static extern bool SetWindowPos(IntPtr h,IntPtr after,int x,int y,int w,int height,uint flags);
    protected override bool ShowWithoutActivation { get{return true;} }
    protected override CreateParams CreateParams {get{var cp=base.CreateParams;cp.ExStyle|=0x08000080;return cp;}}
    PanelData d;
    float scale;
    int height;
    bool hot;
    System.Windows.Forms.Timer timer=new System.Windows.Forms.Timer();
    const int width=722;
    const string white="#f1f4ff",soft="#b5c3dd",mint="#78ecd0",red="#ff9bac";
    public Overlay(PanelData data){
        d=data; height=110+48*d.rows.Length;
        var bounds=Screen.FromHandle(GetForegroundWindow()).WorkingArea;
        scale=Math.Min(Math.Min((bounds.Width-20f)/width,(bounds.Height-20f)/height),Math.Max(1f,bounds.Height/1060f));
        FormBorderStyle=FormBorderStyle.None; ShowInTaskbar=false;StartPosition=FormStartPosition.Manual;
        AutoScaleMode=AutoScaleMode.None;DoubleBuffered=true;TopMost=true;
        Size=new Size(S(width),S(height));Location=new Point(bounds.Right-Width-10,bounds.Top+10);
        Text="风暴小本本 · 对局浮窗";
        timer.Interval=Math.Max(1,d.seconds)*1000;
        timer.Tick+=(o,e)=>{Hide();timer.Stop();};
    }
    void Reveal(){
        Show();SetWindowPos(Handle,new IntPtr(-1),0,0,0,0,0x0053);
        timer.Stop();if(d.seconds>0)timer.Start();
    }
    protected override void WndProc(ref Message m){
        if(m.Msg==0x0312){if(Visible)Hide();else Reveal();return;}
        if(m.Msg==0x21){m.Result=new IntPtr(3);return;}
        base.WndProc(ref m);
        if(m.Msg==0x84){
            var p=PointToClient(Cursor.Position);
            if(p.Y<S(52)&&p.X<S(width-50))m.Result=new IntPtr(2);
        }
    }
    protected override void OnMouseDown(MouseEventArgs e){if(e.X>S(width-50)&&e.Y<S(52))Hide();}
    int S(int n){return (int)Math.Round(n*scale);}
    void box(Graphics g,int x,int y,int w,int h,string color){
        using(var b=new SolidBrush(ColorTranslator.FromHtml(color)))g.FillRectangle(b,S(x),S(y),S(x+w)-S(x),S(y+h)-S(y));
    }
    void label(Graphics g,int x,int y,int w,int h,string value,string color,float size,bool bold=false){
        using(var f=new Font("Microsoft YaHei UI",size*scale,bold?FontStyle.Bold:FontStyle.Regular,GraphicsUnit.Pixel))
            TextRenderer.DrawText(g,value,f,new Rectangle(S(x),S(y),S(w),S(h)),ColorTranslator.FromHtml(color),
               TextFormatFlags.SingleLine|TextFormatFlags.EndEllipsis|TextFormatFlags.NoPrefix|TextFormatFlags.VerticalCenter|TextFormatFlags.NoPadding);
    }
    protected override void OnPaint(PaintEventArgs e){
        var g=e.Graphics;
        box(g,0,0,width,height,"#141c34");
        label(g,14,3,648,26,d.title,white,16,true);
        label(g,14,29,650,22,d.subtitle,soft,12);
        label(g,686,3,28,43,"×",white,23);
        box(g,0,54,width,26,"#344063");
        label(g,14,54,253,26,"阵营     玩家 / 标签",white,13);
        label(g,273,54,196,26,"常用英雄 · 出场数",white,13);
        label(g,478,54,117,26,"同队 · 我的胜率",mint,13);
        label(g,601,54,119,26,"对阵 · 我的胜率",red,13);
        int y=80;
        foreach(var r in d.rows){
            bool ally=r.side=="队友";
            string color=ally?mint:red;
            box(g,0,y,width,47,ally?"#193243":"#332439");
            box(g,0,y,3,47,color);
            label(g,12,y,38,47,r.side,color,13,true);
            label(g,54,y+1,209,23,r.name,white,14,true);
            label(g,54,y+24,209,21,r.tag,r.tag=="无标签"?soft:"#ffda88",13);
            string[] fav=r.fav.Split('\n');
            label(g,273,y+1,197,23,fav[0],white,13);
            if(fav.Length>1)label(g,273,y+24,197,21,fav[1],soft,13);
            label(g,478,y,120,47,r.ally,ally?mint:soft,13,ally);
            label(g,601,y,117,47,r.enemy,ally?soft:red,13,!ally);
            y+=48;
        }
        label(g,14,y,width-20,30,(hot?"Alt + Shift + H 显示 / 隐藏":"在小本本中可重新显示")+
            "     拖动标题移动     "+(d.seconds==0?"手动隐藏":d.seconds+" 秒后隐藏")+"     * 场次含胜负未知，胜率仅计已结算",soft,12);
    }
    [STAThread] static void Main(string[] args){
        SetProcessDPIAware();
        using(var input=new System.IO.StreamReader(Console.OpenStandardInput(),Encoding.UTF8)){
            var d=new JavaScriptSerializer().Deserialize<PanelData>(input.ReadLine());
            using(var win=new Overlay(d)){
                if(args.Length==1){
                    using(var img=new Bitmap(win.Width,win.Height)){win.DrawToBitmap(img,win.ClientRectangle);img.Save(args[0],System.Drawing.Imaging.ImageFormat.Png);}
                    return;
                }
                win.hot=RegisterHotKey(win.Handle,1,0x4005,0x48);
                win.Reveal();
                var t=new Thread(()=>{
                    while(input.ReadLine()=="show")win.BeginInvoke((Action)win.Reveal);
                    win.BeginInvoke((Action)(()=>{UnregisterHotKey(win.Handle,1);Application.ExitThread();}));
                });
                t.IsBackground=true;t.Start();
                Application.Run();
            }
        }
    }
}
