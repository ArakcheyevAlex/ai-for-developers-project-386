import "@typespec/http";
using TypeSpec.Http;

@service(#{ title: "Календарь звонков" })
namespace Calendar;

model MeetingType {
  id: string;
  name: string;
  description: string;
  duration_minutes: int32;
}

model ServiceUnavailable {
  code: "service_unavailable";
  message: string;
}

@route("/api/meeting-types")
@get op listMeetingTypes(): MeetingType[] | {
  @statusCode status: 503;
  @body error: ServiceUnavailable;
};
