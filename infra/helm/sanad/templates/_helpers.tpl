{{/* Common name helpers, shared by every template. */}}

{{- define "sanad.fullname" -}}
{{- printf "%s" .Release.Name | trunc 63 | trimSuffix "-" -}}
{{- end -}}

{{- define "sanad.labels" -}}
app.kubernetes.io/part-of: sanad
app.kubernetes.io/instance: {{ .Release.Name }}
app.kubernetes.io/version: {{ .Values.image.tag | default .Chart.AppVersion | quote }}
app.kubernetes.io/managed-by: {{ .Release.Service }}
helm.sh/chart: {{ printf "%s-%s" .Chart.Name .Chart.Version }}
{{- end -}}

{{/* Selector labels for one component: api | worker | web */}}
{{- define "sanad.selector" -}}
app.kubernetes.io/name: sanad-{{ .component }}
app.kubernetes.io/instance: {{ .root.Release.Name }}
{{- end -}}

{{- define "sanad.image" -}}
{{- printf "%s/sanad-%s:%s" .root.Values.global.imageRegistry .component (.root.Values.image.tag | default .root.Chart.AppVersion) -}}
{{- end -}}

{{/* Env shared by api, worker and migrations: ConfigMap + Secret. */}}
{{- define "sanad.envFrom" -}}
- configMapRef:
    name: {{ include "sanad.fullname" . }}-config
- secretRef:
    name: {{ .Values.existingSecret }}
{{- end -}}

{{- define "sanad.podSecurity" -}}
securityContext:
  {{- toYaml .Values.podSecurityContext | nindent 2 }}
{{- with .Values.global.imagePullSecrets }}
imagePullSecrets:
  {{- toYaml . | nindent 2 }}
{{- end }}
{{- end -}}
