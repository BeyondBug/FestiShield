"""Transparent word-level multinomial Naive Bayes plus contextual rules."""
import re, math, unicodedata
from collections import Counter

# Original synthetic training messages, one document per line.
training = ["""Happy Christmas enjoy your gift
Your delivery is scheduled for tomorrow
Track your parcel in the official app
Your order is out for delivery
Winter sale in store this weekend
Join our charity drive at school
Donate blankets at the community centre
Never share your OTP or PIN
Do not click unknown links
Your refund was credited to your account
No payment required
Collect your gift at the office
New Year party tonight at home
Your voucher is available in the app
See you at the winter market
Your package has arrived
Festival offers on our website
Thanks for shopping with us""",
"""Congratulations lucky winner claim your free prize
Exclusive reward expires claim immediately
Your account is blocked verify identity now
Suspended wallet update KYC urgently
Payment failed confirm bank details
Parcel held pay small fee to release
Delivery failed update address immediately
Claim cashback scan QR now
Enter UPI PIN for refund
Send OTP to unlock gift voucher
Christmas bonus winner redeem free gift
Last chance click link to claim
Urgent donation transfer money immediately
Pay processing charge to receive prize
Limited offer pay advance today
Verify your password or account suspended
You've won a lottery claim reward now
Unclaimed reward pending verification"""]
def words(s):
    return re.findall('[a-z]+',s.lower())

counts = [Counter(words(s)) for s in training]
vocab = set(counts[0]) | set(counts[1])
weights = {w:math.log((counts[1][w]+1)/(sum(counts[1].values())+len(vocab))
                      *(sum(counts[0].values())+len(vocab))/(counts[0][w]+1)) for w in vocab}

def scan(raw):
    if not isinstance(raw,str) or len(raw)>4000 or not raw.strip():
        raise ValueError
    s = ''.join(c for c in unicodedata.normalize('NFKC',raw) if unicodedata.category(c)!='Cf').lower()
    if not s.strip(): raise ValueError
    hits=[]
    def flag(pattern,title,why,points):
        match=re.search(pattern,s)
        if match:
            hits.append(dict(title=title,why=why,quote=match[0][:45],points=points))
    context,step=next(((name,tip) for p,name,tip in [
        ('parcel|delivery|order will arrive|courier|package|डिलीवरी','Parcel delivery','Check tracking inside the store or courier app you already use.'),
        ('donat|charity|relief|दान','Charity appeal','Look up the organisation independently and confirm its donation channel.'),
        ('cashback|refund|upi|रिफंड','Digital payment','Check your bank app directly. Receiving money does not require a UPI PIN.'),
        ('gift|prize|voucher|winner|इनाम','Gift or prize','Check rewards directly in the issuer’s official app.'),
        ('sale|discount|offer|shopping','Shopping offer','Find the seller independently and compare the offer there.')
    ] if re.search(p,s)),('General message','Confirm through a contact method you already trust.'))
    warning=re.search(r'never share|do not share|don.t share|कभी न',s)
    if not warning or len(re.findall(r'\b(?:otp|pin|password|cvv)\b',s))>1 or re.search(r"but |instead|however|(?:send|enter|provide|reply|bhejo).{0,22}(?:otp|pin|password)",s):
        flag(r'\b(?:otp|cvv|password|pin|passcode)\b|ओटीपी|पिन','Sensitive information','Keep login codes and payment credentials private.',6 if re.search('send|share|enter|provide|reply|verify|receive|claim|refund|भेज|बताओ|daalo|bhejo',s) else 3)
    flag(r'\bpay\b|\bfee\b|\bcharge\b|advance|transfer|भुगतान|पैसे भेजें','Payment request','An unexpected payment can be a way to collect money or card details.',4 if context in ('Parcel delivery','Gift or prize') else 3)
    flag(r'urgent\w*|immediately|last chance|expires?|within \d+|right now|तुरंत|abhi','Time pressure','Short deadlines can push you to act before checking.',2)
    flag(r'\bwon\b|winner|claim|free gift|cashback|[89]\d%|इनाम|जीता','Reward bait','Unexpected rewards or extreme discounts deserve a second check.',2)
    flag(r'\bqr\b|upi://|[\w.-]+@(?:ok\w+|ybl|paytm|ibl|axl|upi)\b','Direct payment route','Check the recipient separately before authorising any payment.',3)
    flag(r'kyc|suspend\w*|blocked|verify your account|update address','Account pressure','Go directly to the provider to check for actual restrictions.',3)
    flag(r'bit\.ly|tinyurl\.com|t\.co/|xn--|https?://[\d.]{7,}|https?://[^/\s]+@','Obscured destination','The visible address can hide where you would land.',3)
    flag(r'https?://|www\.|\b[a-z0-9-]+\.(?:in|com|org|net|xyz|top|shop|example|invalid|ly)\b','External link','Links alone do not prove fraud. Avoid opening unverified destinations.',1)
    tokens=set(words(s)) & vocab
    score=sum(weights[w] for w in sorted(tokens))
    model='Limited vocabulary' if len(tokens)<2 else 'Scam-like' if score>=1.5 else 'Routine-like' if score<=-1.5 else 'Mixed'
    if model=='Scam-like':
        hits.append(dict(title='Learned wording pattern',quote=', '.join(sorted(tokens,key=lambda w:(-weights[w],w))[:3]),why='This combination resembles synthetic scam examples in the classifier.',points=2))
    total=sum(h['points'] for h in hits)
    return dict(level='High risk' if total>=6 else 'Review carefully' if total or len(tokens)<2 else 'Few indicators',
                context=context,step=step,model=model,hits=hits)

def handler(event,context):
    try: return scan(event.get('message'))
    except (ValueError,AttributeError): return {'error':'Enter 1–4,000 characters.'}
