import subprocess,pathlib
source=pathlib.Path('detector.py').read_text()
template=pathlib.Path('template.yaml').read_text().replace('          # INSERT','\n'.join('          '+line for line in source.splitlines()))
pathlib.Path('inline.yaml').write_text(template)
subprocess.run(['aws','cloudformation','package','--template-file','inline.yaml','--s3-bucket','festishield-unused-inline','--output-template-file','packaged.json','--use-json','--region','ap-south-1','--no-sign-request'],check=True)
