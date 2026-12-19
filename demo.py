"""Render actual scanner and AWS CLI output as a captioned silent demo."""
from PIL import Image,ImageDraw,ImageFont
import subprocess as sp, textwrap, json, tempfile, pathlib, sys
def run(args,body=''):
    return sp.run(args,input=body,text=True,check=True,capture_output=True).stdout.strip()
build=run(['python3','build.py'])
source=json.loads(pathlib.Path('packaged.json').read_text())['Resources']['Detector']['Properties']['Code']['ZipFile']
assert source.strip()==pathlib.Path('detector.py').read_text().strip()
with tempfile.TemporaryDirectory() as tmp:
    script=pathlib.Path(tmp)/'index.py'
    script.write_text(source)
    result=run([sys.executable,'-c',"""import runpy,sys
fn=runpy.run_path(sys.argv[1])['handler']
r=fn({'message':'Send OTP to claim a voucher'},None)
print(r['level'], '/', r['context'])
print(r['step'])""",str(script)])
mint='#83f1cb'
def font(size,bold=False):
    return ImageFont.truetype('/usr/share/fonts/noto/NotoSans-'+('Bold' if bold else 'Regular')+'.ttf',size)
with tempfile.TemporaryDirectory() as d:
    frames=[]
    def slide(title,caption,lines,seconds):
        im=Image.new('RGB',(1600,900),'#09192e')
        draw=ImageDraw.Draw(im)
        def label(x,y,s,size=28,color='white',bold=False):
            draw.text((x,y),s,font=font(size,bold),fill=color)
        label(85,42,'FESTISHIELD     /     BEYONDBUG',24,mint,True)
        label(1300,42,'WINTER HACKS',22,'#b2ccdc',True)
        label(82,100,title,53,'white',True)
        label(85,193,caption,29,'#bfd7ec')
        draw.rounded_rectangle((80,278,1520,827),24,'#112942',outline='#305475',width=2)
        y=305
        for line,style in lines:
            for chunk in textwrap.wrap(line,90):
                label(122,y,chunk,27,[ '#d5e1f0',mint,'#ffcb9a'][style],bool(style))
                y+=39
        assert y<857,y
        path=d+'/'+str(len(frames))+'.png'
        im.save(path)
        frames.append((path,seconds))
    slide('Check before you click.','For shoppers and families in India, even a small delivery fee can be a warning sign.',[
        ('A text arrives just before Christmas.',1),
        ('“Your Christmas parcel is held. Pay ₹9 within 10 minutes at parcel.example”',2),
        ('Would you pay to keep a gift on schedule?',0),
        ('FestiShield checks the wording without visiting the link.',1),
        ('The next screens show real output from our local Python scanner.',0)],9)
    for title,message in [
        ('A small fee and a short deadline','Your Christmas parcel is held. Pay ₹9 within 10 minutes at parcel.example'),
        ('A reward that asks for a code','You won a New Year gift voucher! Send OTP to claim immediately.'),
        ('A routine delivery update','Your order will arrive tomorrow. Track it in the app.')]:
        out=run(['python3','scan.py'],message)
        slide(title,message,[(s,2 if i==0 else int('  /  ' in s or s=='Next step')) for i,s in enumerate(out.splitlines())],14 if len(out)>300 else 9)
    slide('How the decision works','One detector runs locally and packages for AWS Lambda.',[
        ('01   Check the request',1),('Rules look for codes, payment instructions, urgency and hidden destinations.',0),
        ('02   Compare wording',1),('A Naive Bayes classifier learns from 36 synthetic messages. A scam-like vote adds two points. Rules can flag a message on their own.',0),
        ('03   Explain the result',1),('Six points triggers high risk. Other clues or unfamiliar text prompt review. Few indicators never guarantees safety.',0)],13)
    slide('Building with the AWS CLI','Offline build   /   AWS CloudFormation   /   No cloud deployment',[
        ('$ aws --version',1),(run(['aws','--version']).split(' Linux')[0],0),
        ('$ python3 build.py',1),('Runs aws cloudformation package with inline Lambda code',0),
        (build.splitlines()[0],2),('Local test of the handler extracted from packaged.json',1),
        ('Input  /  Send OTP to claim a voucher',0)]+[(s,2) for s in result.splitlines()],14)
    slide('Pause. Verify. Then decide.','FestiShield   /   BeyondBug',[
        ('Open the official app independently to verify an unexpected request.',1),
        ('Never share payment PINs or one-time passwords.',0),
        ('If you lost money in India, call 1930 immediately.',2),
        ('Report at cybercrime.gov.in',0),
        ('Prototype limitations',1),('English-first, limited Hindi rules, no sender verification or live reputation data.',0)],10)
    listing=pathlib.Path(d)/'list'
    listing.write_text(''.join(f"file \'{p}\'\nduration {t}\n" for p,t in frames)+f"file \'{frames[-1][0]}\'\n")
    sp.run(['ffmpeg','-loglevel','error','-y','-f','concat','-safe','0','-i',str(listing),'-vf','fps=12','-pix_fmt','yuv420p','-c:v','libx264','-preset','veryfast','-movflags','+faststart','FestiShield.mp4'],check=True)
