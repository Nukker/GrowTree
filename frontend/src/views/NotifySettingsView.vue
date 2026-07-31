<template>
  <div class="page">
    <div class="row header">
      <button class="btn btn-sm" @click="$router.back()">← 返回</button>
      <h2 class="page-title" style="margin: 0 0 0 8px">🔔 触达设置</h2>
    </div>

    <p class="muted">配置提醒和周报的接收方式。应用内消息默认开启,邮件和企微需填写配置。</p>

    <div v-if="loading" class="empty">加载中…</div>

    <div v-else>
      <!-- in-app -->
      <div class="card">
        <div class="row">
          <div>
            <strong>📱 应用内消息</strong>
            <div class="muted">在「消息」页查看,默认开启</div>
          </div>
          <div class="spacer"></div>
          <label class="switch">
            <input type="checkbox" :checked="inApp.enabled" @change="toggleInApp" />
            <span>{{ inApp.enabled ? '开' : '关' }}</span>
          </label>
        </div>
      </div>

      <!-- email -->
      <div class="card">
        <div class="row">
          <strong>✉️ 邮件</strong>
          <span v-if="email.configured" class="pill green">已配置</span>
          <span v-else class="pill">未配置</span>
          <div class="spacer"></div>
          <button class="btn btn-sm" @click="expandEmail = !expandEmail">
            {{ expandEmail ? '收起' : '配置' }}
          </button>
        </div>
        <div v-if="expandEmail" class="cfg">
          <p class="muted">用你自己的邮箱 SMTP 发送。以 QQ 邮箱为例:开启 SMTP 服务后用授权码作密码。</p>
          <div class="field">
            <label>SMTP 服务器</label>
            <input v-model="emailForm.smtp_host" class="input" placeholder="smtp.qq.com" />
          </div>
          <div class="row" style="gap: 8px">
            <div class="field" style="flex: 1">
              <label>端口</label>
              <input v-model.number="emailForm.smtp_port" class="input" placeholder="465" />
            </div>
            <div class="field" style="flex: 1">
              <label>SSL</label>
              <select v-model="emailForm.use_ssl" class="input">
                <option :value="true">开(465)</option>
                <option :value="false">关(587/STARTTLS)</option>
              </select>
            </div>
          </div>
          <div class="field">
            <label>邮箱账号</label>
            <input v-model="emailForm.username" class="input" placeholder="you@qq.com" />
          </div>
          <div class="field">
            <label>授权码 / 密码</label>
            <input
              v-model="emailForm.password"
              type="password"
              class="input"
              :placeholder="email.configured ? '已保存,留空则不修改' : '邮箱授权码'"
            />
          </div>
          <div class="field">
            <label>收件邮箱</label>
            <input v-model="emailForm.to_addr" class="input" placeholder="接收提醒的邮箱" />
          </div>
          <div class="row" style="gap: 8px">
            <button class="btn btn-primary btn-sm" @click="saveEmail">保存</button>
            <button class="btn btn-sm" :disabled="!email.configured" @click="test('email')">
              发送测试
            </button>
          </div>
        </div>
      </div>

      <!-- wecom -->
      <div class="card">
        <div class="row">
          <strong>💬 企业微信</strong>
          <span v-if="wecom.configured" class="pill green">已配置</span>
          <span v-else class="pill">未配置</span>
          <div class="spacer"></div>
          <button class="btn btn-sm" @click="expandWecom = !expandWecom">
            {{ expandWecom ? '收起' : '配置' }}
          </button>
        </div>
        <div v-if="expandWecom" class="cfg">
          <p class="muted">在企微群里添加「群机器人」,把它的 Webhook 地址粘贴进来。</p>
          <div class="field">
            <label>Webhook 地址</label>
            <input
              v-model="wecomForm.webhook_url"
              class="input"
              :placeholder="wecom.configured ? '已保存,留空则不修改' : 'https://qyapi.weixin.qq.com/...'"
            />
          </div>
          <div class="row" style="gap: 8px">
            <button class="btn btn-primary btn-sm" @click="saveWecom">保存</button>
            <button class="btn btn-sm" :disabled="!wecom.configured" @click="test('wecom')">
              发送测试
            </button>
          </div>
        </div>
      </div>

      <!-- reminders & weekly report -->
      <h3 class="section-title">定时提醒</h3>
      <p class="muted">提醒会通过上面已开启的渠道发送(应用内 + 邮件 / 企微)。</p>

      <!-- daily reminder -->
      <div class="card">
        <div class="row">
          <div>
            <strong>📝 每日打卡提醒</strong>
            <div class="muted">当天没有学习记录时提醒你</div>
          </div>
          <div class="spacer"></div>
          <label class="switch">
            <input type="checkbox" v-model="rem.daily_enabled" @change="saveReminders" />
            <span>{{ rem.daily_enabled ? '开' : '关' }}</span>
          </label>
        </div>
        <div v-if="rem.daily_enabled" class="cfg">
          <div class="field">
            <label>提醒时间</label>
            <input type="time" v-model="rem.daily_time" class="input" @change="saveReminders" />
          </div>
          <button class="btn btn-sm" @click="sendNow('daily')">立即发送一条试试</button>
        </div>
      </div>

      <!-- weekly report -->
      <div class="card">
        <div class="row">
          <div>
            <strong>📊 每周成长周报</strong>
            <div class="muted">汇总上周学习时长、打卡、学科分布</div>
          </div>
          <div class="spacer"></div>
          <label class="switch">
            <input type="checkbox" v-model="rem.weekly_enabled" @change="saveReminders" />
            <span>{{ rem.weekly_enabled ? '开' : '关' }}</span>
          </label>
        </div>
        <div v-if="rem.weekly_enabled" class="cfg">
          <div class="row" style="gap: 8px">
            <div class="field" style="flex: 1">
              <label>星期</label>
              <select v-model.number="rem.weekly_weekday" class="input" @change="saveReminders">
                <option v-for="(w, i) in weekdays" :key="i" :value="i">{{ w }}</option>
              </select>
            </div>
            <div class="field" style="flex: 1">
              <label>时间</label>
              <input type="time" v-model="rem.weekly_time" class="input" @change="saveReminders" />
            </div>
          </div>
          <button class="btn btn-sm" @click="sendNow('weekly')">立即发送一份试试</button>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup>
import { computed, onMounted, reactive, ref } from 'vue'

import { notifyApi } from '@/api'

const loading = ref(false)
const channels = ref([])
const expandEmail = ref(false)
const expandWecom = ref(false)

const byType = (t) => channels.value.find((c) => c.channel_type === t) || {}
const inApp = computed(() => byType('in_app'))
const email = computed(() => byType('email'))
const wecom = computed(() => byType('wecom'))

const emailForm = reactive({
  smtp_host: '',
  smtp_port: 465,
  use_ssl: true,
  username: '',
  password: '',
  to_addr: '',
})
const wecomForm = reactive({ webhook_url: '' })

const weekdays = ['周一', '周二', '周三', '周四', '周五', '周六', '周日']
const rem = reactive({
  daily_enabled: false,
  daily_time: '20:00',
  weekly_enabled: false,
  weekly_weekday: 0,
  weekly_time: '09:00',
})

async function load() {
  loading.value = true
  try {
    channels.value = await notifyApi.channels()
    // Prefill non-secret hints from summary.
    emailForm.smtp_host = email.value.summary?.smtp_host || emailForm.smtp_host
    emailForm.to_addr = email.value.summary?.to_addr || emailForm.to_addr
    Object.assign(rem, await notifyApi.reminderSettings())
  } finally {
    loading.value = false
  }
}

async function saveReminders() {
  try {
    await notifyApi.saveReminderSettings({ ...rem })
  } catch (e) {
    alert(e.message)
  }
}

async function sendNow(type) {
  try {
    const res = await notifyApi.sendReminderNow(type)
    if (res.skipped) {
      alert(
        type === 'daily'
          ? '当前没有需要提醒的孩子(可能都已打卡或还没添加孩子)'
          : '还没有孩子,无法生成周报',
      )
    } else {
      alert('已发送,去「消息」看看 ✅')
    }
  } catch (e) {
    alert(e.message)
  }
}

async function toggleInApp(e) {
  await notifyApi.saveChannel({ channel_type: 'in_app', enabled: e.target.checked })
  await load()
}

async function saveEmail() {
  const config = {
    smtp_host: emailForm.smtp_host.trim(),
    smtp_port: emailForm.smtp_port || 465,
    use_ssl: emailForm.use_ssl,
    username: emailForm.username.trim(),
    to_addr: emailForm.to_addr.trim(),
  }
  // Only send password when the user typed one (blank = keep existing).
  if (emailForm.password) config.password = emailForm.password
  try {
    await notifyApi.saveChannel({ channel_type: 'email', enabled: true, config })
    emailForm.password = ''
    await load()
    alert('已保存')
  } catch (e) {
    alert(e.message)
  }
}

async function saveWecom() {
  const config = {}
  if (wecomForm.webhook_url) config.webhook_url = wecomForm.webhook_url.trim()
  try {
    await notifyApi.saveChannel({ channel_type: 'wecom', enabled: true, config })
    wecomForm.webhook_url = ''
    await load()
    alert('已保存')
  } catch (e) {
    alert(e.message)
  }
}

async function test(channelType) {
  try {
    const res = await notifyApi.test(channelType)
    const status = res[channelType]
    alert(status === 'success' ? '测试消息已发送 ✅' : '发送失败,请检查配置')
    await load()
  } catch (e) {
    alert(e.message)
  }
}

onMounted(load)
</script>

<style scoped>
.header {
  margin-bottom: 12px;
  align-items: center;
}
.cfg {
  margin-top: 12px;
  border-top: 1px solid var(--gt-border);
  padding-top: 12px;
}
.pill.green {
  background: #e8f5ee;
  color: var(--gt-green-dark);
  margin-left: 8px;
}
.switch {
  display: flex;
  align-items: center;
  gap: 6px;
  font-size: 14px;
}
.section-title {
  margin: 20px 0 4px;
  font-size: 16px;
}
</style>
