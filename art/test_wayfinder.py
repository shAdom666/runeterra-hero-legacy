import json,os,pathlib,subprocess,sys,tempfile
repo=pathlib.Path(__file__).resolve().parents[1]
jdk=pathlib.Path(os.environ['JAVA_HOME'])/'bin' if os.environ.get('JAVA_HOME') else None
def tool(name):
 return str(jdk/(name+('.exe' if os.name=='nt' else ''))) if jdk else name
def path(points):
 return ';'.join(','.join(map(str,p)) for p in points)
routes=json.loads((repo/'src/main/resources/assets/runeterra/routes/wayroads.json').read_text('utf-8'))
with tempfile.TemporaryDirectory() as temp:
 dest=pathlib.Path(temp)
 inputs=dest/'routes.txt'
 inputs.write_text(''.join(f"{hero}|{path(road['main'])}|{path(road['cut'])}\n" for hero,road in routes.items()),encoding='utf-8')
 subprocess.run([tool('javac'),'-d',str(dest),str(repo/'src/main/java/local/runeterra/RoadCourse.java'),str(repo/'src/test/java/local/runeterra/RoadCourseCheck.java')],check=True)
 subprocess.run([tool('java'),'-cp',str(dest),'local.runeterra.RoadCourseCheck',str(inputs)],check=True)
