// Run from a trusted checkout of deepseek-ai/deepseek-harness at e018ed8b99.
// Node 24.22.0 (test environment). No install, subprocess, write, network or OS runner.
import assert from 'node:assert/strict'
import { registerHooks } from 'node:module'
import { pathToFileURL } from 'node:url'
import { resolve, join } from 'node:path'
import { realpathSync, readFileSync } from 'node:fs'
const file = p => pathToFileURL(resolve('packages',p)).href
const nameMap = new Map(Object.entries({
  '@deepseek-ai/dsh-error':'util/error/src/index.ts',
  '@deepseek-ai/dsh-util-values':'util/values/src/index.ts',
  '@deepseek-ai/dsh-sandbox':'sandbox/sandbox/src/roots.ts',
  '@deepseek-ai/dsh-fs':'fs/fs/src/errno.ts',
}))
registerHooks({resolve(name, context, next) {
  if (nameMap.has(name)) return {url:file(nameMap.get(name)),shortCircuit:true}
  return next(name,context)
}})
const pkg=JSON.parse(readFileSync('package.json','utf8'))
assert.equal(pkg.name,'@deepseek-ai/dsh-root')
const load=p=>import(file(p+'.ts'))
const {workspaceWritableRoots,writableRoots}=await load('sandbox/sandbox/src/roots')
const {bwrapProfileArgs,BWRAP_DENIAL_SIGNATURES}=await load('util/bwrap/src/index')
const {isPathUnder}=await load('fs/fs-sandbox/src/containment')
const {classifyRunnerFailure,matchesSignature,isRunnerSpawnFailure}=await load('sandbox/sandbox/src/diagnostics')
const {remoteSandboxPolicy}=await load('sandbox/sandbox/src/remote-policy')
const {approveEscalation,validateEscalationArgs}=await load('sandbox/sandbox/src/escalation')
const ws=realpathSync.native('packages/sandbox'), extra=realpathSync.native('packages/fs')
const p={mode:'workspace-write',workspaceRoot:ws,additionalWritableRoots:[extra,ws,extra],sessionId:'example'}
const ro={...p,mode:'read-only'}
const checks=[]
async function test(group,label,fn){
 await fn()
 checks.push({id:checks.length+1,group,label,result:'pass'})
}
await test('roots','只读模式无可写根',()=>assert.deepEqual(writableRoots(ro),[]))
await test('roots','物理根去重并保序',()=>assert.deepEqual(workspaceWritableRoots(p),[ws,extra]))
await test('roots','额外根指向文件时拒绝',()=>assert.throws(()=>workspaceWritableRoots({...p,additionalWritableRoots:[resolve('package.json')]}),{code:'SANDBOX_INVALID_ROOT'}))
await test('roots','额外根缺失时拒绝',()=>assert.throws(()=>workspaceWritableRoots({...p,additionalWritableRoots:[join(extra,'nonexistent-report-example-9972')]}),{code:'SANDBOX_INVALID_ROOT'}))
await test('roots','只读 bwrap 参数不含可写绑定',()=>assert.equal(bwrapProfileArgs(ro).includes('--bind'),false))
await test('roots','工作区 bwrap 先临时挂载再依次绑定两个根',()=>assert.deepEqual(bwrapProfileArgs(p).slice(-8),['--tmpfs','/tmp','--bind',ws,ws,'--bind',extra,extra]))
await test('fs','根目录本身被包含',async()=>assert.equal(await isPathUnder(ws,ws),true))
await test('fs','根内尚不存在的文件被包含',async()=>assert.equal(await isPathUnder(join(ws,'report.txt'),ws),true))
await test('fs','同名前缀的相邻目录不被包含',async()=>assert.equal(await isPathUnder(join(ws+'-old','report.txt'),ws),false))
await test('fs','不同目录不被包含',async()=>assert.equal(await isPathUnder(extra,ws),false))
const req={effectiveMode:'read-only',requestedMode:'workspace-write',subject:'command',justification:'write report.txt'}
const review=verdict=>({agent:{},toolName:'bash',callId:'example',approver:{request:async()=>verdict}})
await test('ask','空白理由被拒绝',()=>assert.throws(()=>validateEscalationArgs('workspace-write','  '),{code:'SANDBOX_ESCALATION_INVALID_ARGUMENT'}))
await test('ask','没有审批服务时拒绝扩大权限',()=>assert.rejects(approveEscalation(req,{}),{code:'SANDBOX_ESCALATION_UNAVAILABLE'}))
await test('ask','明确拒绝保留拒绝码',()=>assert.rejects(approveEscalation(req,review('rejected')),{code:'SANDBOX_ESCALATION_REJECTED'}))
await test('ask','取消且调用未中止时返回取消码',()=>assert.rejects(approveEscalation(req,review('cancelled')),{code:'SANDBOX_ESCALATION_CANCELLED'}))
await test('ask','模拟批准一次只返回请求模式',async()=>assert.equal(await approveEscalation(req,review('allowed-once')),'workspace-write'))
await test('ask','同级请求保留原模式',async()=>assert.equal(await approveEscalation({...req,effectiveMode:p.mode},{}),p.mode))
const notice='landlock-run: partial enforcement (older Landlock ABI)'
const fatal='landlock-run: ruleset creation failed'
const rules=[{allowedExitCodes:[125],fatalSignatures:['landlock-run: '],informationalLines:[notice]}]
await test('diag','只有部分执行通知不能判定 runner 故障',()=>assert.equal(classifyRunnerFailure(125,notice,rules),undefined))
await test('diag','通知之后的致命行决定故障详情',()=>assert.deepEqual(classifyRunnerFailure(125,notice+'\n'+fatal,rules),{detail:fatal}))
await test('diag','退出码不匹配时不归为 runner 故障',()=>assert.equal(classifyRunnerFailure(1,fatal,rules),undefined))
await test('diag','非零退出加只读诊断符合 bwrap 拒绝特征',()=>assert.equal(matchesSignature(1,'Read-only file system',BWRAP_DENIAL_SIGNATURES),true))
await test('diag','成功退出不标拒绝',()=>assert.equal(matchesSignature(0,'Read-only file system',BWRAP_DENIAL_SIGNATURES),false))
await test('diag','信号退出不标拒绝',()=>assert.equal(matchesSignature(null,'Read-only file system',BWRAP_DENIAL_SIGNATURES),false))
const err={code:'ENOENT',path:'demo-run',syscall:'spawn demo-run'}
await test('diag','可用工作目录加明确的启动错误',()=>assert.equal(isRunnerSpawnFailure(err,'demo-run',ws),true))
await test('diag','无效工作目录时不归因于 runner',()=>assert.equal(isRunnerSpawnFailure(err,'demo-run',resolve('package.json')),false))
await test('remote','显式目标目录取代本地根，省略本地授权和会话',async()=>assert.deepEqual(await remoteSandboxPolicy(p,'/srv/project',()=>assert.fail()),{mode:p.mode,workspaceRoot:'/srv/project'}))
await test('remote','未指明目录时使用目标默认目录',async()=>assert.deepEqual(await remoteSandboxPolicy(ro,undefined,async()=>'/srv/default'),{mode:ro.mode,workspaceRoot:'/srv/default'}))
await test('remote','没有策略时不查询目标默认目录',async()=>assert.equal(await remoteSandboxPolicy(undefined,undefined,()=>assert.fail()),undefined))
const examples=[]
for (const [title,status,stderr,expected] of [
 ['搜索无匹配',1,notice,'ordinary'],
 ['权限拒绝',1,notice+'\nreport.txt: Permission denied','denied'],
 ['启动器故障',125,notice+'\n'+fatal,'runner'],
 ['仅通知与 125',125,notice,'ordinary']
]){
 const details=classifyRunnerFailure(status,stderr,rules)
 const denied=!details && matchesSignature(status,stderr,['permission denied'])
 const actual=details?'runner':denied?'denied':'ordinary'
 await test('diag',title+' · 组合判断',()=>assert.equal(actual,expected))
 examples.push({title,status,stderr,actual,detail:details?.detail})
}
console.log(JSON.stringify({platform:process.platform,node:process.version,packageVersion:pkg.version,passed:checks.length,checks,examples},null,2))
